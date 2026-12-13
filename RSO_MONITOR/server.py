from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from urllib.parse import urlparse,parse_qs
from pathlib import Path
import json,sys,math,core,threading,webbrowser,hashlib,time,gzip,sqlite3,os,struct,functools,queue,socket,ssl
from datetime import datetime,timezone,timedelta
from contextlib import closing
from urllib.parse import urlsplit
from fetch_assets import valid_tle
ROOT=Path(__file__).resolve().parent
GP_UPDATE_LOCK=threading.Lock()
GP_LAST_ATTEMPT={}
TRAFFIC_LOCK=threading.RLock()
TRAFFIC_JOBS={}
STATE_LOCK=threading.Lock()
class StateBusy(Exception):pass

# R39: one teaching adapter over the existing coupled_preview, not a second solver.
WORKSHOP_CASES={
    'power_air': {'title':'Электропитание и очистка атмосферы','faults':{'f_load':400.,'f_capture_gain':-.6}},
    'water_oxygen': {'title':'Восстановление воды и электролиз','faults':{'f_recovery':-.0012,'f_electro':-.0005}},
    'heat_air': {'title':'Теплоотвод и газовый баланс','faults':{'f_radiator':-150.,'f_resp':.0005}},
}
WORKSHOP_ACTIONS={'f_load':'Устранить дополнительную электрическую нагрузку','f_capture_gain':'Восстановить эффективность удаления CO₂','f_recovery':'Восстановить возврат воды','f_electro':'Восстановить электролиз','f_radiator':'Восстановить теплоотвод','f_resp':'Восстановить номинальный метаболический приток (условие опыта)'}
# R44: ordered conceptual ORU maintenance, using the existing fault_plan integrator.
# Generic educational block, not a reconstruction of actual OGA maintenance procedures.
WORKSHOP_MAINTENANCE=('isolate','disconnect','remove','replace','connect','energize','verify')
WORKSHOP_MAINTENANCE_TIMES=(30.,35.,40.,45.,50.,55.,60.)
WORKSHOP_MAINTENANCE_STATES=('Неисправность электролиза','Блок изолирован','Разъёмы отсоединены','Блок снят','Исправный блок установлен','Разъёмы подключены','Поток восстановлен, проверка не завершена','Расчётная проверка завершена')
def workshop_maintenance(actions):
    if not isinstance(actions,list) or len(actions)>len(WORKSHOP_MAINTENANCE) or tuple(actions)!=WORKSHOP_MAINTENANCE[:len(actions)]:
        raise ValueError('Нарушена последовательность обслуживания: сначала изоляция, затем отключение, снятие, установка, подключение, включение и проверка')
    common=dict(control={'target':[0.,0.,0.],'torque_limit':.25,'extended':True},sample_times=list(range(5,100,5)))
    nominal=core.coupled_preview(core.EPOCH,0.,100.,100.,**common)
    plan=[(0.,{}),(20.,{'f_electro':-.0005})]
    for i,op in enumerate(actions):
        if op=='isolate':plan.append((WORKSHOP_MAINTENANCE_TIMES[i],{'f_electro':-.001}))
        elif op=='energize':plan.append((WORKSHOP_MAINTENANCE_TIMES[i],{}))
    observed=core.coupled_preview(core.EPOCH,0.,100.,100.,fault_plan=plan,**common)
    samples=observed['samples']; done=len(actions)==len(WORKSHOP_MAINTENANCE)
    # Model-level return of the specified flow and stoichiometric rates. No actual hardware qualification.
    checked=done and all(abs(x['observations']['electro_rate']-.001)<1e-12 and abs(x['observations']['h2_rate']-.002)<1e-12 for x in samples if x['dt']>=60.)
    return {'case':'oga_replacement','title':'Замена учебного блока электролиза','nominal':nominal['samples'],'observed':samples,'epoch':core.EPOCH,'dimensions':observed['integrated_dimensions'],'scope':observed['scope'],'certified':False,'fault_start':20,'repair_time':55,'actions':actions,'accepted':checked,'residual_count':int('energize' not in actions),'unexpected_count':0,'maintenance_state':WORKSHOP_MAINTENANCE_STATES[len(actions)],'maintenance_time':WORKSHOP_MAINTENANCE_TIMES[len(actions)-1] if actions else 20.}

# R45: one event history for all four equipment items. Replay on the same fixed
# grid guarantees unchanged prior samples; no hidden restart of the resource state.
LINKED_DEVICES={
    'oga':('Стек электролиза','eq_oga',.5,0.),
    'water':('Блок восстановления воды / фильтр','eq_water',1.,0.),
    'thermal':('Насос теплоносителя','eq_thermal',.5,0.),
    'battery':('Резервная ветвь аккумуляторов','eq_battery',.5,.5)}
LINKED_DURATION=240
LINKED_MAX_COMMANDS=42

def linked_maintenance(actions,*,dynamic=False):
    if not isinstance(actions,list) or len(actions)>LINKED_MAX_COMMANDS:raise ValueError('Некорректный журнал обслуживания')
    counts={k:0 for k in LINKED_DEVICES};factors={v[1]:1. for v in LINKED_DEVICES.values()};factors['eq_arm_power']=0.;factors['eq_filter']=1.
    plan={0.:dict(factors)};factors.update({v[1]:v[2] for v in LINKED_DEVICES.values()});factors['eq_filter']=7.;plan[20.]=dict(factors)
    events=[];angles=list(core.ARM_INITIAL);motions=[];tooled=set()
    for i,command in enumerate(actions):
        if not isinstance(command,dict):raise ValueError('Команда должна быть объектом')
        k,op=command.get('device'),command.get('op');dt=25.+5*i
        if not isinstance(k,str) or not isinstance(op,str):raise ValueError('Некорректный идентификатор команды')
        if k=='arm':
            if op!='move' or set(command) not in ({'device','op','angles'},{'device','op','target'}):raise ValueError('Команда манипулятора: углы или XYZ')
            target=command['angles'] if 'angles' in command else core.arm_inverse(command['target'],angles)
            motion=core.arm_motion(angles,target);factors['eq_arm_power']=0. if dynamic else motion['power_w'];plan[dt]=dict(factors)
            motions.append({'dt':dt,'start':angles,'end':list(target),'tool':False,**({} if dynamic else motion)});angles=list(target)
            events.append({'device':'arm','op':'move','dt':dt,'end_dt':dt+5.,'angles':angles});factors['eq_arm_power']=0.;plan[dt+5.]=dict(factors)
        elif dynamic and op=='tool':
            if set(command)!={'device','op'} or k not in counts or counts[k]!=2 or k in tooled:raise ValueError('Инструмент: сначала изолируйте и отключите выбранный блок; один цикл на блок')
            tooled.add(k);motions.append({'dt':dt,'start':angles[:],'end':angles[:],'tool':True});events.append({'device':k,'op':'tool','dt':dt,'end_dt':dt+5.});plan[dt]=dict(factors)
        else:
            if dynamic and op=='remove' and k not in tooled:raise ValueError('Перед снятием выполните цикл контактного инструмента')
            if set(command)!={'device','op'} or not isinstance(k,str) or k not in counts or counts[k]>=7 or op!=WORKSHOP_MAINTENANCE[counts[k]]:raise ValueError('Нарушена последовательность обслуживания выбранного блока')
            counts[k]+=1;key=LINKED_DEVICES[k][1]
            if op=='isolate':factors[key]=LINKED_DEVICES[k][3]
            if op=='replace' and k=='water':factors['eq_filter']=1.
            if op=='energize':factors[key]=1.
            plan[dt]=dict(factors);events.append({'device':k,'op':op,'dt':dt})
    if len(actions)+sum(7-v for v in counts.values())+(len(counts)-len(tooled) if dynamic else 0)>LINKED_MAX_COMMANDS:raise ValueError('Недостаточно времени в учебном сеансе для всех обязательных операций')
    common=dict(control={'target':[0.,0.,0.],'torque_limit':.25,'extended':True},sample_times=list(range(1,LINKED_DURATION)),step=1.)
    if dynamic:
        from functools import lru_cache
        @lru_cache(maxsize=4096)
        def rest(t):return core.engineering_motion(core.ARM_INITIAL,core.ARM_INITIAL,0.)
        @lru_cache(maxsize=4096)
        def path(t):
            q=list(core.ARM_INITIAL)
            for motion in motions:
                if t<motion['dt']:break
                if t<=motion['dt']+core.ARM_MOVE_S:
                    return core.engineering_motion(motion['start'],motion['end'],t-motion['dt'],motion['tool'])
                q=motion['end']
            return core.engineering_motion(q,q,0.)
        # Quarter-second grid, one owner; action boundaries lie exactly on the grid.
        common['step']=.25
        for motion in motions:
            # Finite preflight diagnostics, not continuous collision/torque certification.
            for j in range(41):
                a=core.engineering_motion(motion['start'],motion['end'],j/8,motion['tool'])
                if a['electrical_w']>2500 or max(map(abs,a['joint_torque_nm']))>15000 or a['contact_force_n']>100:raise ValueError('Превышен учебный предел привода или силы инструмента')
        nominal=core.coupled_preview(core.EPOCH,0.,100.,LINKED_DURATION,fault_plan=[(0.,{v[1]:1. for v in LINKED_DEVICES.values()})],engineering_path=rest,**common)
        observed=core.coupled_preview(core.EPOCH,0.,100.,LINKED_DURATION,fault_plan=sorted(plan.items()),engineering_path=path,**common)
    else:
        nominal=core.coupled_preview(core.EPOCH,0.,100.,LINKED_DURATION,fault_plan=[(0.,{v[1]:1. for v in LINKED_DEVICES.values()})],**common)
        observed=core.coupled_preview(core.EPOCH,0.,100.,LINKED_DURATION,fault_plan=sorted(plan.items()),**common)
    samples=observed['samples'];by_time={z['dt']:z for z in samples};verified={k:False for k in counts}
    for z in samples:
        if dynamic:
            z['arm']=path(z['dt']);continue
        q=list(core.ARM_INITIAL);active=None
        for motion in motions:
            if z['dt']<motion['dt']:break
            u=min(1.,(z['dt']-motion['dt'])/5.);q=core.add(motion['start'],core.scale(core.sub(motion['end'],motion['start']),u))
            if u<1:active=motion
        z['arm']={**core.arm_fk(q),'velocity_rad_s':active['velocity_rad_s'] if active else [0.]*7,'viscous_torque_nm':active['viscous_torque_nm'] if active else [0.]*7}
    for z in nominal['samples']:z['arm']=rest(z['dt']) if dynamic else core.arm_fk(core.ARM_INITIAL)
    for event in events:
        if event['op']!='verify':continue
        k=event['device'];o=by_time[event['dt']]['observations']
        verified[k]={'oga':abs(o['electro_rate']-.001)<1e-12 and abs(o['h2_rate']-.002)<1e-12,
            'water':abs(o['recovery_rate']-.0024)<1e-12 and abs(o['water_pump_head_pa']-core.EQUIPMENT_PARAMETERS['water_head_pa'])<1e-8,
            'thermal':abs(o['coolant_flow_kg_s']-core.EQUIPMENT_PARAMETERS['coolant_flow_kg_s'])<1e-12 and o['equipment_heat_rejection_w']>0,
            'battery':o['equipment_battery_branches']==2 and o['battery_terminal_v']>0}[k]
    return {'case':'dynamic_maintenance' if dynamic else 'linked_maintenance','title':'Динамическое обслуживание · четыре блока' if dynamic else 'Комплексное обслуживание · четыре блока','nominal':nominal['samples'],'observed':samples,'epoch':core.EPOCH,'dimensions':observed['integrated_dimensions'],'scope':observed['scope']+(' 44 координаты, динамический радиатор и батарейные ветви; обратная динамика 7R на закреплённом основании; локальный упругий инструмент, не квалификация МКС.' if dynamic else ' Стационарные учебные насосы, теплообмен и эквивалентная батарея.'), 'certified':False,'fault_start':20,'repair_time':events[-1]['dt'] if events else 20,'maintenance_time':events[-1].get('end_dt',events[-1]['dt']) if events else 20,'next_command_time':25+5*len(actions),'arm_angles':angles,'actions':actions,'events':events,'devices':[{ 'id':k,'title':v[0],'count':counts[k],'verified':verified[k],'tool_completed':k in tooled} for k,v in LINKED_DEVICES.items()],'accepted':all(verified.values()),'residual_count':sum(not v for v in verified.values()),'unexpected_count':0,'duration':LINKED_DURATION,'replay':{'release':core.RELEASE,'step_s':common['step'],'fault_plan':sorted(plan.items()),'control':common['control'],'initial_state':samples[0]['state'],'equipment_parameters':core.EQUIPMENT_PARAMETERS,'arm_axes':core.ARM_AXES,'arm_offsets_m':core.ARM_OFFSETS,'arm_initial_deg':core.ARM_INITIAL,'arm_limit_deg':core.ARM_LIMIT_DEG,'arm_step_deg':core.ARM_STEP_DEG,'arm_move_s':core.ARM_MOVE_S,'arm_damping_Nms_rad':core.ARM_DAMPING,'arm_efficiency':core.ARM_EFFICIENCY,'resource_envelope':None,**({'engineering':{'link_masses_kg':core.ARM_LINK_MASS,'link_inertias_kg_m2':core.ARM_LINK_INERTIA,'payload_kg':core.ARM_PAYLOAD_KG,'radiator_capacity_j_k':core.R46_RADIATOR_CAPACITY,'tool_k_n_m':core.R46_TOOL_K,'tool_d_ns_m':core.R46_TOOL_D,'tool_gap_m':core.R46_TOOL_GAP,'tool_stroke_m':core.R46_TOOL_STROKE,'motions':motions}} if dynamic else {})}}

# R47: one persistent teaching state, not telemetry. Explicit simulation-clock
# advances; no hidden wall-clock evolution or replay from the original epoch.
SPATIAL_LOCK=threading.Lock()
SPATIAL_STATE=ROOT/'data'/'workshop_spatial_state.json'
def spatial_session(req, path=None):
    import os,uuid
    path=Path(path or SPATIAL_STATE)
    if not isinstance(req,dict) or req.get('mode')!='study' or req.get('op') not in ('load','start','advance','reset','capture_preview','capture_commit','release_cargos'):raise ValueError('R47: только учебная сессия')
    op=req['op']
    if op=='capture_preview':return spatial_capture_preview(req,path)
    if op in ('capture_commit','release_cargos'):return spatial_topology_event(req,path)
    allowed={'mode','op'} if op=='load' else {'mode','op','target','contact','revision','free_cm'} if op in ('start','reset') else {'mode','op','target','revision'}
    if set(req)-allowed:raise ValueError('Неизвестная команда R47')
    with SPATIAL_LOCK:
        prior=json.loads(path.read_text()) if path.exists() else None
        if prior is not None and (prior.get('schema')!='rso-spatial-checkpoint-v1' or prior.get('release') not in ('R47','R48','R49','R50')):raise ValueError('Неподдерживаемая версия состояния')
        def result(z,samples):
            return {'case':'spatial_dynamics','dimensions':58,'epoch':core.EPOCH,'elapsed':z['elapsed'],'revision':z['revision'],'observed':samples,'contact':z['contact'],'free_cm':z.get('free_cm',False),'target':z['target'],'attached':z.get('attached',[]),'last_topology_event':z.get('last_topology_event'),'released':z.get('released',[]),'certified':False,'scope':'Учебная модель. Время на паузе между командами; '+('свободная отдача основания относительно центра масс, общая внешняя ускоряющая сила в ЦМ. ' if z.get('free_cm',False) else 'фиксированное поступательное основание, динамическое вращение. ')+'Локальная плоскость, не модель коллизий МКС. Закреплённые грузы входят в общую инерцию; освобождённые тела экспортируются.'}
        if op=='load':return result(prior,[prior['last']]) if prior else {'case':'spatial_dynamics','empty':True}
        if op=='start' and prior is not None:raise ValueError('Состояние уже существует; загрузите его или явно сбросьте')
        if op in ('advance','reset') and (prior is None or req.get('revision')!=prior['revision']):raise ValueError('Состояние изменилось; загрузите актуальную версию')
        old=prior if op=='advance' else None
        target=req.get('target',list(core.ARM_INITIAL))
        if not isinstance(target,list) or len(target)!=7 or any(type(a) not in (int,float) or not math.isfinite(a) or abs(a-b)>.3000000001 for a,b in zip(target,core.ARM_INITIAL)):raise ValueError('Учебный диапазон R47: ±0,3° относительно исходной конфигурации для каждого сустава')
        contact=old['contact'] if old else req.get('contact',True)
        free_cm=old.get('free_cm',False) if old else req.get('free_cm',False)
        if type(contact) is not bool or type(free_cm) is not bool:raise ValueError('Контакт и режим ЦМ: логические значения')
        elapsed=old['elapsed'] if old else 0.
        if elapsed+4>120:raise ValueError('Предел локального эксперимента 120 с; требуется новая эпоха и квалификация среды')
        tip=core.arm_fk(core.ARM_INITIAL)['tip_m'];cmd={'target_rad':[math.radians(a) for a in target],'normal':[0.,1.,0.],'plane_m':tip[1]+.025,'contact':contact,'free_cm':free_cm,'attached':old.get('attached',[]) if old else []}
        r=core.coupled_preview(core.EPOCH+elapsed,duration=4,step=.0125,control={'target':[0.,0.,0.],'torque_limit':.25,'extended':True},fault_plan=[(0.,{k:1. for k in core.EQUIPMENT_FACTORS})],sample_times=[i/4 for i in range(1,17)],spatial_path=lambda t:cmd,spatial_checkpoint=old)
        samples=r['samples']
        for z in samples:
            z['dt']+=elapsed;z['arm']=z['observations']['spatial_arm']
        last=samples[-1];new={'schema':'rso-spatial-checkpoint-v1','release':'R50','attached':cmd['attached'],'last_topology_event':old.get('last_topology_event') if old else None,'released':old.get('released',[]) if old else [],'revision':uuid.uuid4().hex,'elapsed':elapsed+4,'contact':contact,'free_cm':free_cm,'target':target,'state':last['state'],'environment':r['environment'],'last':last}
        # Commit only after the complete successful integration; one atomic file.
        tmp=path.with_suffix('.tmp')
        try:
            with tmp.open('w') as f:json.dump(new,f,ensure_ascii=False,allow_nan=False);f.flush();os.fsync(f.fileno())
            os.replace(tmp,path)
        finally:
            if tmp.exists():tmp.unlink()
        return result(new,samples)

# R58: one checkpoint, optional server-owned simulation clock, same integrator.
# The clock is explicit, never resumes automatically after server restart.
RESOURCE_STATE=ROOT/'data'/'workspace_resource_state.json'
RESOURCE_LOCK=threading.Lock()
RESOURCE_CLOCK_LOCK=threading.Lock()
RESOURCE_CLOCK={'path':None,'thread':None,'stop':None,'error':None,'speed':1.}
def resource_clock_info(path):
    with RESOURCE_CLOCK_LOCK:
        match=RESOURCE_CLOCK['path']==path
        thread=RESOURCE_CLOCK['thread'] if match else None
        return {'running':bool(thread and thread.is_alive()),'error':RESOURCE_CLOCK['error'] if match else None,'speed':RESOURCE_CLOCK['speed'] if match else 1.}

def resource_clock_loop(path,revision,stop,speed):
    try:
        while not stop.is_set():
            begin=time.monotonic()
            result=resource_session({'mode':'study','op':'session_advance','revision':revision},path,_clock_worker=True)
            revision=result['revision'];stop.wait(max(0.,result['step_duration']/speed-(time.monotonic()-begin)))
    except Exception as e:
        with RESOURCE_CLOCK_LOCK:RESOURCE_CLOCK['error']=str(e)
    finally:stop.set()

# R65: actual physical evidence owns maintenance acceptance, not availability.
def resource_evidence(k,o,physical=False,thermal=False):
    def near(name,value):
        x=o.get(name);return isinstance(x,(int,float)) and math.isfinite(x) and math.isclose(x,value,rel_tol=1e-8,abs_tol=1e-12)
    def positive(name):
        x=o.get(name);return isinstance(x,(int,float)) and math.isfinite(x) and x>0.
    if k=='oga':
        names=('electro_rate','h2_rate','electro_power')
        ok=near('electro_rate',.001) and near('h2_rate',.002) and positive('electro_power')
    elif k=='water':
        names=('recovery_rate','water_pump_flow_mol_s','water_pump_head_pa')
        ok=near('recovery_rate',.0024) and near('water_pump_flow_mol_s',core.EQUIPMENT_PARAMETERS['water_flow_mol_s']) and positive('water_pump_head_pa')
    elif k=='thermal':
        names=('water_coolant_flow_kg_s','ammonia_coolant_flow_kg_s','cabin_water_w') if physical else ('coolant_flow_kg_s','equipment_heat_rejection_w')
        d=o.get('thermal_control_fraction',1.)
        if physical:
            g=o.get('hydraulic_conductance_w_k',[])
            ok=d>0 and near(names[0],d*core.R61_WATER_FLOW) and near(names[1],d*core.R61_AMMONIA_FLOW) and positive('cabin_water_w') and len(g)==3 and all(v>0 for v in g)
        else:ok=d>0 and near(names[0],d*core.EQUIPMENT_PARAMETERS['coolant_flow_kg_s']) and positive(names[1])
    elif k=='battery':
        names=('battery_terminal_v','battery_current_a')+(('battery_1_current_a','battery_2_current_a') if thermal else ())
        ok=o.get('equipment_battery_branches')==2 and positive('battery_terminal_v') and abs(o.get('battery_current_a',0.))>1e-12
        if thermal:ok=ok and all(abs(o.get(n,0.))>1e-12 for n in names[2:])
        if physical:ok=ok and o.get('battery_1_connected') is True and o.get('battery_2_connected') is True and abs(o.get('bus_power_residual_w',math.inf))<1e-8
    else:raise ValueError('Неизвестный блок обслуживания')
    return {'verified':bool(ok),'values':{name:o.get(name) for name in names}}

# One checkpoint owns alarm lifecycle. Existing temperature and energy criteria;
# deficit/trend diagnostics are not crew safety certification.
def resource_fdir(row,physical=False,thermal=False):
    o=row['observations'];y=row['state'];out={}
    def alarm(k,text,level='alarm'):out[k]={'text':text,'level':level}
    if not core.R59_CABIN_CONTROL_LOW<=y[7]<=core.R59_CABIN_CONTROL_HIGH:alarm('temp','Температура вне учебного диапазона 18–27 °C')
    if y[6]<4*3600000:alarm('energy','Энергия ниже учебного порога 4 кВт·ч','warning')
    if len(y)<35:return out
    for k,n,target,text in [('oga','electro_rate',.001,'Электролиз'),('water','recovery_rate',.0024,'Восстановление воды')]:
        if o.get(n,0.)<target-1e-12:alarm(k,text+': фактический поток ниже номинала')
    if o.get('o2_rate',0.)< -1e-12:alarm('oxygen_balance','Кислород: расходуется запас O₂','warning')
    if o.get('co2_rate',0.)>1e-12:alarm('co2_balance','CO₂: накопление превышает удаление','warning')
    if o.get('water_rate',0.)< -1e-12:alarm('water_balance','Вода: расходуется запас','warning')
    if o.get('capture_rate',0.)<=0 and o.get('resp_rate',0.)>0:alarm('capture','Удаление CO₂ отсутствует')
    for k,i,n in [('oxygen_stock',22,'O₂'),('water_stock',25,'Вода'),('fuel_stock',31,'Топливо')]:
        if y[i]<=0:alarm(k,n+': запас исчерпан')
    if o.get('power_isolated'):alarm('power_loss','Потеря питания обеих шин: исполнительные нагрузки отключены')
    for key,label in [('solar_connected','Солнечный источник'),('zvezda_connected','Шина Звезда'),('destiny_connected','Шина Destiny')]:
        if o.get(key) is False:alarm(key,label+': разомкнут контактор')
    if o.get('equipment_battery_branches',2)<2:alarm('battery','АКБ: отсутствует резервная ветвь','warning')
    if o.get('thermal_priority_shed_w',0.)>0:alarm('thermal_priority','Термоконтроль: тепловое ограничение неприоритетной нагрузки','warning')
    if o.get('shed_w',0.)>0:alarm('shed','Электроснабжение: ограничение неприоритетной нагрузки','warning')
    if o.get('thermal_control_fraction',1.)>0 and 'equipment_thermal_fraction' in o:
        d=o.get('thermal_control_fraction',1.)
        if physical:
            for k,n,q,label in [('eq_loop_water','water_coolant_flow_kg_s',core.R61_WATER_FLOW,'Водяной'),('eq_loop_ammonia','ammonia_coolant_flow_kg_s',core.R61_AMMONIA_FLOW,'Аммиачный')]:
                if o.get(n,0.)<d*q-1e-12:alarm(k,label+' контур: расход ниже команды автоматики')
            if y[7]>=core.R59_CABIN_CONTROL_HIGH and o.get('tdot',0.)>0:alarm('thermal_capacity','Теплоотвод: температура растёт на верхней границе')
        elif o.get('coolant_flow_kg_s',0.)<d*core.EQUIPMENT_PARAMETERS['coolant_flow_kg_s']-1e-12:alarm('thermal','Теплоноситель: недостаточный фактический расход')
    return out

def resource_alarm_update(previous,rows,physical=False,thermal=False):
    state={k:dict(v) for k,v in previous.items()}
    for row in rows:
        detected=resource_fdir(row,physical,thermal);t=row['dt']
        for k,v in state.items():
            if v['active'] and k not in detected:v.update(active=False,cleared_s=t)
        for k,v in detected.items():
            old=state.get(k,{})
            if not old.get('active'):state[k]={**v,'active':True,'acknowledged':False,'first_s':t,'last_s':t,'occurrence':old.get('occurrence',0)+1}
            else:state[k].update(**v,last_s=t)
    return state

def resource_migrate(z):
    if z is None:return None
    if 'maintenance_evidence' not in z:
        z['maintenance_evidence']={}
        z['maintenance']={k:min(v,6) for k,v in z.get('maintenance',{}).items()}
    if 'alarms' not in z:z['alarms']=resource_alarm_update({},[z['last']],z.get('physical_network',False),z.get('thermal_network',False))
    return z

def resource_save(path,new):
    import os,tempfile
    fd,tmp=tempfile.mkstemp(prefix='.'+path.name+'.',dir=path.parent)
    try:
        with os.fdopen(fd,'w') as f:json.dump(new,f,ensure_ascii=False,allow_nan=False);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def resource_session(req,path=None,*,_clock_worker=False):
    import os,uuid,tempfile
    path=Path(path or RESOURCE_STATE).resolve()
    if not isinstance(req,dict) or req.get('mode')!='study':raise ValueError('Только учебный аппарат')
    op=req.get('op')
    if op=='session_pause':
        if set(req)!={'mode','op'}:raise ValueError('Некорректная пауза')
        with RESOURCE_CLOCK_LOCK:
            thread=RESOURCE_CLOCK['thread'] if RESOURCE_CLOCK['path']==path else None
            if thread and thread.is_alive():RESOURCE_CLOCK['stop'].set()
        if thread and thread.is_alive():thread.join(timeout=30.)
        return resource_session({'mode':'study','op':'session_load'},path)
    if op=='session_run':
        if set(req)-{'mode','op','revision','speed'}:raise ValueError('Некорректная команда часов')
        speed=req.get('speed',1.)
        if type(speed) not in (int,float) or speed not in (1,10):raise ValueError('Выберите 1× или 10×')
        with RESOURCE_LOCK:
            prior=json.loads(path.read_text()) if path.exists() else None
            if not prior or prior['revision']!=req.get('revision'):raise ValueError('Загрузите актуальную ревизию')
            with RESOURCE_CLOCK_LOCK:
                if RESOURCE_CLOCK['thread'] and RESOURCE_CLOCK['thread'].is_alive():raise ValueError('Модельные часы уже запущены')
                stop=threading.Event();thread=threading.Thread(target=resource_clock_loop,args=(path,prior['revision'],stop,speed),daemon=True,name='RSO resource clock')
                RESOURCE_CLOCK.update(path=path,thread=thread,stop=stop,error=None,speed=speed);thread.start()
        return resource_session({'mode':'study','op':'session_load'},path)
    if op=='session_status':
        if set(req)!={'mode','op'}:raise ValueError('Некорректный запрос часов')
        op='session_load'
    allowed={'mode','op','revision','alarm'} if op=='session_ack' else {'mode','op'} if op=='session_load'  else {'mode','op','revision','faults','maintenance','cancel_maintenance','arm_target','fan','target','torque_limit'} if op=='session_advance' else {'mode','op','revision','t','angle','fan','target','torque_limit','faults','live_equipment','live_arm','arm_target','thermal_network','priority_load','practical_exam','distributed_network','physical_network'}
    if op not in ('session_load','session_start','session_reset','session_advance','session_ack') or set(req)-allowed:raise ValueError('Некорректная команда связанного сеанса')
    with RESOURCE_LOCK:
        if op!='session_load' and not _clock_worker and resource_clock_info(path)['running']:raise ValueError('Сначала поставьте серверные часы на паузу')
        prior=resource_migrate(json.loads(path.read_text())) if path.exists() else None
        if prior and (prior.get('schema') not in ('rso-resource-checkpoint-v1','rso-resource-checkpoint-v2','rso-resource-checkpoint-v3','rso-resource-checkpoint-v4','rso-resource-checkpoint-v5') or len(prior.get('state',[]))!=((58 if prior.get('live_arm',False) else 44 if prior.get('live_equipment',False) else 35)+(2 if prior.get('thermal_network',False) else 0)+(4 if prior.get('distributed_network',False) else 0))):raise ValueError('Несовместимое сохранённое состояние')
        def result(z,rows):
            return {'case':'resource_session','clock':resource_clock_info(path),'title':'Связанный аппарат · R61' if z.get('physical_network') else 'Связанный аппарат · R60' if z.get('distributed_network') else 'Связанный аппарат · R59' if z.get('thermal_network') else 'Связанный аппарат · R58' if z.get('live_equipment') else 'Связанный аппарат · R57','revision':z['revision'],'epoch':z['epoch'],'elapsed':z['elapsed'],'dimensions':len(z['state']),'observed':rows,'faults':z['faults'],'live_equipment':z.get('live_equipment',False),'live_arm':z.get('live_arm',False),'thermal_network':z.get('thermal_network',False),'distributed_network':z.get('distributed_network',False),'physical_network':z.get('physical_network',False),'priority_load':z.get('priority_load',False),'assessment':z.get('assessment'),'arm_target':z.get('arm_target'),'step_duration':4 if z.get('live_arm') else 10,'maintenance':z.get('maintenance',{}),'maintenance_evidence':z.get('maintenance_evidence',{}),'alarms':z.get('alarms',{}),'config':z.get('config',{}),'last_action':z.get('last_action'),'scope':('Учебный аппарат; динамическая полутень, оборудование, шаг '+('0,0125 с' if z.get('live_arm') else '1 с')+'; остановка при выходе из области модели; не ТМИ, не полётный допуск' if z.get('live_equipment') else 'Учебный аппарат; фиксированное Солнце/режим тени; до 300 с; шаг 1 с; не ТМИ, не полётный допуск'),'certified':False}
        if op=='session_load':return result(prior,[prior['last']]) if prior else {'empty':True,'clock':resource_clock_info(path)}
        if op=='session_start' and prior:raise ValueError('Состояние уже существует: загрузите или сбросьте явно')
        if op in ('session_reset','session_advance','session_ack') and (not prior or req.get('revision')!=prior['revision']):raise ValueError('Устаревшая ревизия; загрузите актуальное состояние')
        if op=='session_ack':
            key=req.get('alarm');alarm=prior['alarms'].get(key) if isinstance(key,str) else None
            if not alarm or not alarm['active']:raise ValueError('Нет активного предупреждения')
            alarm.update(acknowledged=True,ack_s=prior['elapsed']);prior['revision']=uuid.uuid4().hex
            resource_save(path,prior);return result(prior,[prior['last']])
        old=prior if op=='session_advance' else None
        live=old.get('live_equipment',False) if old else req.get('live_equipment',False)
        arm=old.get('live_arm',False) if old else req.get('live_arm',False)
        thermal=old.get('thermal_network',False) if old else req.get('thermal_network',False)
        distributed=old.get('distributed_network',False) if old else req.get('distributed_network',False)
        if type(distributed) is not bool or (distributed and not thermal):raise ValueError('R60 требует R59')
        physical=old.get('physical_network',False) if old else req.get('physical_network',False)
        if type(physical) is not bool or (physical and not distributed):raise ValueError('R61 требует R60')
        priority=old.get('priority_load',False) if old else req.get('priority_load',False)
        if type(thermal) is not bool or type(priority) is not bool or (thermal and not live) or (priority and not thermal):raise ValueError('Некорректная конфигурация R59')
        if type(live) is not bool or type(arm) is not bool or (arm and not live):raise ValueError('Некорректный режим оборудования')
        exam=old.get('assessment') if old else None
        if not old and type(req.get('practical_exam',False)) is not bool:raise ValueError('Некорректный режим зачёта')
        if not old and req.get('practical_exam',False):
            if not (thermal and priority and live):raise ValueError('Зачёт требует R59 с регуляторами')
            exam={'status':'IN_PROGRESS','deadline_s':600.,'violations':[],'completed_actions':0}
        if exam and old and 'faults' in req:raise ValueError('Зачёт: восстановление только по процедурам обслуживания')
        target_arm=req.get('arm_target',old.get('arm_target') if old else list(core.ARM_INITIAL))
        if arm and (not isinstance(target_arm,list) or len(target_arm)!=7 or any(type(a) not in (int,float) or not math.isfinite(a) or abs(a-b)>.3000000001 for a,b in zip(target_arm,core.ARM_INITIAL))):raise ValueError('Учебный диапазон R47: ±0,3° относительно исходной конфигурации')
        if not arm and 'arm_target' in req:raise ValueError('Нет активного 7R в данном сеансе')
        faults=req.get('faults',old['faults'] if old else {})
        if exam and not old:faults={'eq_oga':.5,'eq_thermal':.5,'eq_battery':.5,'eq_filter':7.}
        allowed_faults=set(core.DIAGNOSIS_AXES+ (core.EQUIPMENT_FACTORS+('eq_filter','f_capture_gain') if live else ())+(core.R64_NETWORK_CONTROLS if physical else ()))
        if not isinstance(faults,dict) or set(faults)-allowed_faults or any(type(v) not in (int,float) or not math.isfinite(v) for v in faults.values()):raise ValueError('Некорректные учебные потоки')
        if physical and (not all(0<=faults.get(k,1.)<=1 for k in ('eq_loop_water','eq_loop_ammonia')) or faults.get('eq_battery_remaining',2) not in (1,2)):raise ValueError('R64: команда насоса или ветви вне области')
        if physical and (faults.get('eq_power_isolated',0.) not in (0.,1.) or (arm and faults.get('eq_power_isolated',0.))):raise ValueError('R65: изоляция питания только в 50D без активного 7R')
        if physical and (faults.get('eq_thermal_priority',0.) not in (0.,1.) or (faults.get('eq_thermal_priority',0.) and not priority)):raise ValueError('R65: тепловой приоритет требует регулятор нагрузки')
        if physical and (any(faults.get(k,1.) not in (0.,1.) for k in ('eq_solar_connected','eq_zvezda_connected','eq_destiny_connected')) or (arm and not faults.get('eq_destiny_connected',1.))):raise ValueError('R65: некорректная коммутация; фидер оборудования нельзя отключить в 64D')
        if physical and not all(0<=faults.get(k,1. if k.endswith('_valve') else 0.)<=1 for k in ('eq_water_valve','eq_ammonia_valve','eq_water_bypass','eq_ammonia_bypass','eq_water_reserve','eq_ammonia_reserve')):raise ValueError('R65: гидравлическая команда вне [0,1]')
        counts=dict(old.get('maintenance',{})) if old else {};evidence=dict(old.get('maintenance_evidence',{})) if old else {};last_action=old.get('last_action') if old else None
        if live:
            faults={**{k:1. for k in core.EQUIPMENT_FACTORS},'eq_filter':1.,**faults}
        if 'cancel_maintenance' in req:
            k=req['cancel_maintenance']
            if exam or not live or not isinstance(k,str) or k not in LINKED_DEVICES or not 0<counts.get(k,0)<7 or set(req)!={'mode','op','revision','cancel_maintenance'}:raise ValueError('Отмена незавершённой процедуры только вне зачёта')
            counts[k]=0;evidence.pop(k,None);last_action={'device':k,'op':'cancel','dt':old['elapsed']}
        if 'maintenance' in req:
            if not live or 'faults' in req:raise ValueError('Обслуживание требует расширенного сеанса и отдельной команды')
            c=req['maintenance'];k=c.get('device') if isinstance(c,dict) else None;op_name=c.get('op') if isinstance(c,dict) else None
            if not isinstance(c,dict) or set(c)!={'device','op'} or k not in LINKED_DEVICES:raise ValueError('Неизвестный блок обслуживания')
            count=counts.get(k,0)
            if count>=len(WORKSHOP_MAINTENANCE) or op_name!=WORKSHOP_MAINTENANCE[count]:raise ValueError('Нарушена последовательность обслуживания')
            key=LINKED_DEVICES[k][1]
            if op_name=='isolate':faults[key]=LINKED_DEVICES[k][3]
            if op_name=='replace' and k=='water':faults['eq_filter']=1.
            if op_name=='energize':
                faults[key]=1.
                if physical and k=='thermal':faults.update(eq_loop_water=1.,eq_loop_ammonia=1.,eq_water_valve=1.,eq_ammonia_valve=1.,eq_water_bypass=0.,eq_ammonia_bypass=0.,eq_water_reserve=0.,eq_ammonia_reserve=0.)
            if physical and k=='battery' and op_name=='isolate':faults['eq_battery_remaining']=2
            evidence.pop(k,None);counts[k]=count+1;last_action={'device':k,'op':op_name,'dt':old['elapsed']}
        elif 'faults' in req and live and any(0<c<len(WORKSHOP_MAINTENANCE) for c in counts.values()):raise ValueError('Завершите начатую процедуру обслуживания перед изменением потоков')
        elif 'faults' in req and live:
            for k,v in LINKED_DEVICES.items():
                if counts.get(k)==len(WORKSHOP_MAINTENANCE) and (faults[v[1]]!=1 or (k=='water' and faults['eq_filter']!=1) or (k=='thermal' and any(faults.get(key,1.)!=1 for key in ('eq_loop_water','eq_loop_ammonia')))):counts[k]=0
        config=old['config'] if old else {'angle':float(req.get('angle',0)), 'fan':float(req.get('fan',150)), 'control':{'extended':True,'target':req.get('target',[10,15,20]),'torque_limit':float(req.get('torque_limit',.5))}}
        if old and any(k in req for k in ('fan','target','torque_limit')):
            if not live:raise ValueError('Изменение управления в сеансе требует R58')
            config={**config,'control':dict(config['control'])}
            if 'fan' in req:config['fan']=float(req['fan'])
            for k in ('target','torque_limit'):
                if k in req:config['control'][k]=req[k]
        epoch=old['epoch'] if old else float(req.get('t',core.EPOCH));elapsed=old['elapsed'] if old else 0.
        if not live and elapsed+10>300:raise ValueError('Конец учебного интервала 300 с; необходимо отдельное исследование смены среды')
        # The established R46 equipment path at rest; no independent resource solver.
        idle=core.engineering_motion(core.ARM_INITIAL,core.ARM_INITIAL,0.) if live and not arm else None
        segment=4. if arm else 10.
        cmd={'target_rad':[math.radians(a) for a in target_arm],'normal':[0.,1.,0.],'plane_m':0.,'contact':False,'free_cm':True,'attached':[]} if arm else None
        r=core.coupled_preview(epoch+elapsed,config['angle'],config['fan'],segment,step=.0125 if arm else 1.,control=config['control'],sample_times=list(range(1,int(segment))),fault_plan=[(0.,faults)],resource_checkpoint=old if not arm else None,engineering_path=(lambda t:idle) if idle is not None else None,spatial_path=(lambda t:cmd) if arm else None,spatial_checkpoint=old if arm else None,live_environment=live,thermal_network=thermal,priority_load=priority,distributed_network=distributed,physical_network=physical)
        if 'maintenance' in req and last_action['op']=='verify':
            k=last_action['device'];checks=[resource_evidence(k,row['observations'],physical,thermal) for row in r['samples']]
            if not all(c['verified'] for c in checks):raise ValueError('Расчётная проверка восстановленного потока не пройдена: '+json.dumps(checks[-1]['values'],ensure_ascii=False))
            evidence[k]={'status':'PASS_SCOPED_SAMPLES','start_s':elapsed,'end_s':elapsed+segment,'sample_count':len(checks),'values':checks[-1]['values']}
        # A newly detected physical defect invalidates the historical verification.
        for k in list(evidence):
            if counts.get(k)!=7:evidence.pop(k,None);continue
            if k in ('oga','water') and not resource_evidence(k,r['samples'][-1]['observations'],physical,thermal)['verified']:
                counts[k]=0;evidence.pop(k,None)
            elif k=='thermal' and (faults.get('eq_thermal',1.)<1 or (physical and (min(faults.get('eq_loop_water',1.),faults.get('eq_loop_ammonia',1.))<1 or min(faults.get('eq_water_valve',1.),faults.get('eq_ammonia_valve',1.))<1 or max(faults.get('eq_water_bypass',0.),faults.get('eq_ammonia_bypass',0.),faults.get('eq_water_reserve',0.),faults.get('eq_ammonia_reserve',0.))>0 or faults.get('eq_power_isolated',0.) or not faults.get('eq_destiny_connected',1.)))):
                counts[k]=0;evidence.pop(k,None)
            elif k=='battery' and faults.get('eq_battery',1.)<1:
                counts[k]=0;evidence.pop(k,None)
        rows=r['samples'];
        for z in rows:z['dt']+=elapsed
        if exam and exam['status']=='IN_PROGRESS':
            exam=dict(exam);violations=set(exam['violations'])
            if any(not core.R59_CABIN_CONTROL_LOW<=z['state'][7]<=core.R59_CABIN_CONTROL_HIGH for z in rows):violations.add('TEMPERATURE_SAMPLE')
            if any(z['state'][6]<core.coupled_parameters()['battery_capacity']/4 for z in rows):violations.add('ENERGY_SAMPLE')
            if elapsed+segment>exam['deadline_s']:violations.add('TIME_LIMIT')
            exam.update(violations=sorted(violations),completed_actions=sum(counts.values()))
            if violations:exam.update(status='FAIL_SCOPED',finished_s=elapsed+segment)
            elif all(counts.get(k)==len(WORKSHOP_MAINTENANCE) for k in LINKED_DEVICES):exam.update(status='PASS_SCOPED',finished_s=elapsed+segment)
        last=rows[-1];new={'schema':'rso-resource-checkpoint-v5' if physical else 'rso-resource-checkpoint-v4' if distributed else 'rso-resource-checkpoint-v3' if thermal else 'rso-resource-checkpoint-v2' if live else 'rso-resource-checkpoint-v1','live_equipment':live,'live_arm':arm,'thermal_network':thermal,'distributed_network':distributed,'physical_network':physical,'priority_load':priority,'assessment':exam,'arm_target':target_arm if arm else None,'free_cm':arm,'attached':[],'maintenance':counts,'maintenance_evidence':evidence,'alarms':resource_alarm_update(old.get('alarms',{}) if old else {},rows,physical,thermal),'last_action':last_action,'revision':uuid.uuid4().hex,'epoch':epoch,'elapsed':elapsed+segment,'config':config,'faults':faults,'state':last['state'],'environment':r['environment'],'last':last}
        resource_save(path,new)
        if op in ('session_start','session_reset'):
            with RESOURCE_CLOCK_LOCK:
                if RESOURCE_CLOCK['path']==path:RESOURCE_CLOCK['error']=None
        return result(new,rows)

def _spatial_weld_cargos(model,v,attached,mass,mass2,approach,tangent):
    """One shared construction for preview and committed weld. The fixture is a
    teaching premise, not a geometric acquisition or collision detector."""
    import numpy as np
    cargos=[]
    for i,mm in enumerate([mass]+([mass2] if mass2 else [])):
        shift=2.*len(attached);tool=np.array([0.,shift+(.8*(-1 if i==0 else 1) if mass2 else 0.),0.]);r=np.array([-.4,.1,.2]);spin=np.array([.03,-.01,.04]);cv=model['tip_linear']@v+np.cross(model['tip_angular']@v,tool)+np.array([-approach,tangent,.04])-np.cross(spin,r)
        cargos.append({'mass':mm,'inertia':np.diag([.1*mm,.1125*mm,.125*mm]),'offset':r,'tool_offset':tool,'velocity':cv,'spin':spin})
    return cargos

def spatial_topology_event(req,path):
    """Explicit zero-duration event; revision check + integration checkpoint transaction."""
    import os,uuid,numpy as np
    release=req['op']=='release_cargos'
    allowed={'mode','op','revision'} if release else {'mode','op','revision','mass','mass2','approach','tangent'}
    if req.get('mode')!='study' or set(req)-allowed:raise ValueError('Недопустимая команда R50')
    def scalar(key,default,lo,hi):
        x=req.get(key,default)
        if type(x) not in (int,float) or not math.isfinite(x) or not lo<=x<=hi:raise ValueError('Учебный диапазон: '+key)
        return float(x)
    with SPATIAL_LOCK:
        if not path.exists():raise ValueError('Начните свободную сессию')
        old=json.loads(path.read_text());attached=old.get('attached',[])
        if old.get('schema')!='rso-spatial-checkpoint-v1' or old.get('revision')!=req.get('revision') or not old.get('free_cm'):raise ValueError('Нужна актуальная свободная сессия')
        y=old['state'];env=old['environment'];cargos=None
        if not release:
            mass=scalar('mass',80,1,1000);mass2=scalar('mass2',0,0,1000);approach=scalar('approach',.12,0,1);tangent=scalar('tangent',.08,-1,1)
            if 0<mass2<1:raise ValueError('Масса второго груза не менее 1 кг')
            model=core.arm_spatial_state(y,{'attached':attached},{},impulse_metric=True);A=model['mass'];z=np.r_[y[14:17],y[51:58]];v=np.r_[-A[:3,3:]@z/model['mass_total'],z]
            cargos=_spatial_weld_cargos(model,v,attached,mass,mass2,approach,tangent)
        change=core.arm_topology_transition(y,env,attached,cargos,release=release);
        for c in change['released']:c['epoch']=core.EPOCH+old['elapsed']
        state=change['state'];tip=core.arm_fk(core.ARM_INITIAL)['tip_m']
        cmd={'target_rad':[math.radians(a) for a in old['target']],'normal':[0.,1.,0.],'plane_m':tip[1]+.025,'contact':old['contact'],'free_cm':True,'attached':change['attached']}
        ctrl=core.coupled_control({'target':[0.,0.,0.],'torque_limit':.25,'extended':True},4.)
        _,obs=core.coupled_rates(state,env,0.,100.,control=ctrl,resource_faults={k:1. for k in core.EQUIPMENT_FACTORS},spatial_command=cmd)
        lon,lat,h=core.geodetic(core.to_fixed(state[:3],core.EPOCH+old['elapsed']))
        last={'dt':old['elapsed'],'state':state,'lon':lon,'lat':lat,'alt_km':h,'observations':obs,'arm':obs['spatial_arm']}
        event={k:v for k,v in change['event'].items() if k!='impulse'}
        new={**old,'release':'R50','revision':uuid.uuid4().hex,'state':state,'last':last,'attached':change['attached'],'last_topology_event':event,'released':old.get('released',[])+change['released']}
        tmp=path.with_suffix('.tmp')
        try:
            with tmp.open('w') as f:json.dump(new,f,ensure_ascii=False,allow_nan=False);f.flush();os.fsync(f.fileno())
            os.replace(tmp,path)
        finally:
            if tmp.exists():tmp.unlink()
        return {'case':'spatial_dynamics','dimensions':58,'epoch':core.EPOCH,'elapsed':new['elapsed'],'revision':new['revision'],'observed':[last],'contact':new['contact'],'free_cm':True,'target':new['target'],'attached':new['attached'],'last_topology_event':event,'released':new['released'],'certified':False,'scope':'R50: идеальное крепление в заданной точке, дальнейшее движение с инерцией груза; освобождённые тела экспортируются, отдельно не интегрируются.'}

def spatial_capture_preview(req,path=None):
    """Read-only teaching event, optionally at the last accepted free-CM snapshot."""
    if req.get('mode')!='study' or req.get('op')!='capture_preview' or set(req)-{'mode','op','revision','mass','mass2','approach','tangent','friction','restitution','latch'}:raise ValueError('Некорректная команда контактного опыта')
    def scalar(key,default,lo,hi):
        x=req.get(key,default)
        if type(x) not in (int,float) or not math.isfinite(x) or not lo<=x<=hi:raise ValueError('Учебный диапазон: '+key)
        return float(x)
    mass=scalar('mass',80,1,1000);mass2=scalar('mass2',0,0,1000);approach=scalar('approach',.12,0,1);tangent=scalar('tangent',.08,-1,1)
    mu=scalar('friction',.3,0,2);e=scalar('restitution',0,0,1);latch=req.get('latch',False)
    if type(latch) is not bool:raise ValueError('Режим захвата: логический')
    angles=list(core.ARM_INITIAL);v=[0.]*13;revision=req.get('revision');elapsed=None;attached=[]
    if revision is not None:
        with SPATIAL_LOCK:
            path=Path(path or SPATIAL_STATE)
            if not path.exists():raise ValueError('Нет сохранённого состояния')
            z=json.loads(path.read_text())
            attached=z.get('attached',[])
            if z.get('revision')!=revision or not z.get('free_cm'):raise ValueError('Нужна актуальная свободная сессия ЦМ')
            y=z['state'];arm=z['last']['observations']['spatial_arm'];angles=[math.degrees(x) for x in y[44:51]]
            v=arm['base_velocity_from_com_m_s']+y[14:17]+y[51:58];elapsed=z['elapsed']
    # Cargo velocity is relative to the tip point, specified by input and a
    # fixed educational offset and spin. Position coincidence is a premise.
    import numpy as np
    offset=np.array([-.4,.1,.2]);spin=np.array([.03,-.01,.04]);y=[0.]*58;y[44:51]=np.radians(angles).tolist()
    metric=core.arm_spatial_state(y,{'attached':attached}, {},impulse_metric=True)
    cv=metric['tip_linear']@np.asarray(v)+np.array([-approach,tangent,.04])-np.cross(spin,offset)
    if revision is not None and latch:
        if 0<mass2<1 or e!=0:raise ValueError('Идеальное замыкание: e=0, масса второго груза не менее 1 кг')
        result=core.arm_capture_network(angles,v,_spatial_weld_cargos(metric,np.asarray(v),attached,mass,mass2,approach,tangent),attached=attached)
    elif mass2:
        if mass2<1 or not latch or e!=0:raise ValueError('Два груза: только идеальный одновременный захват, масса каждого от 1 кг, e=0')
        def cargo(mass,tool,r,spin,relative):
            tool=np.asarray(tool);r=np.asarray(r);spin=np.asarray(spin)
            point_v=metric['tip_linear']@np.asarray(v)+np.cross(metric['tip_angular']@np.asarray(v),tool)
            return {'mass':mass,'inertia':np.diag([.1*mass,.1125*mass,.125*mass]),'offset':r,'tool_offset':tool,'velocity':point_v+np.asarray(relative)-np.cross(spin,r),'spin':spin}
        result=core.arm_capture_network(angles,v,[cargo(mass,[0,-.8,0],offset,spin,[-approach,tangent,.04]),cargo(mass2,[0,.8,0],[-.3,.1,-.2],[-.01,.04,-.02],[-approach,-tangent,.03])],attached=attached)
    else:result=core.arm_capture_event(angles,v,cv,spin,mass,np.diag([.1*mass,.1125*mass,.125*mass]),offset,[1,0,0],friction=mu,restitution=e,latch=latch,attached=attached)
    return {**result,'case':'capture_preview','certified':False,'state_mutated':False,'source_revision':revision,'elapsed':elapsed,'angles_deg':angles,'inputs':{'mass':mass,'mass2':mass2,'approach':approach,'tangent':tangent,'friction':mu,'restitution':e,'latch':latch}}

def workshop_preview(case,actions):
    if case=='oga_replacement':return workshop_maintenance(actions)
    if case=='linked_maintenance':return linked_maintenance(actions)
    if case=='dynamic_maintenance':return linked_maintenance(actions,dynamic=True)
    if case not in WORKSHOP_CASES or not isinstance(actions,list) or any(not isinstance(a,str) or a not in WORKSHOP_ACTIONS for a in actions) or len(set(actions))!=len(actions):raise ValueError('Некорректный учебный случай / коррекция')
    # No live orbit/time dependency. The training epoch is explicitly frozen.
    faults=WORKSHOP_CASES[case]['faults']; residual={k:v for k,v in faults.items() if k not in actions}
    common=dict(control={'target':[0.,0.,0.],'torque_limit':.25,'extended':True},sample_times=list(range(5,100,5)))
    nominal=core.coupled_preview(core.EPOCH,0.,100.,100.,**common)
    observed=core.coupled_preview(core.EPOCH,0.,100.,100.,fault_plan=[(0.,{}),(20.,faults),(60.,residual)],**common)
    # Exact repair selection is a teaching criterion, not a proof of physical identifiability.
    return {'case':case,'title':WORKSHOP_CASES[case]['title'],'nominal':nominal['samples'],'observed':observed['samples'],'epoch':core.EPOCH,'dimensions':observed['integrated_dimensions'],'scope':observed['scope'],'certified':False,'fault_start':20,'repair_time':60,'actions':actions,'accepted':bool(actions) and set(actions)==set(faults),'residual_count':len(residual),'unexpected_count':len(set(actions)-set(faults))}

def traffic_job(req):
    g=float(req.get('gate',10));step=float(req.get('step',60))
    if not math.isfinite(g) or not 0<g<=1000:raise ValueError('Недопустимый порог')
    offline=req.get('ephemerides');plan=req.get('plan')
    if offline is not None:
        if plan is not None:raise ValueError('Выберите один режим скрининга')
        if not isinstance(offline,dict) or not isinstance(offline.get('ephemerides'),list):raise ValueError('Контракт каталога эфемерид')
        budget=req.get('node_budget',4096)
        if not isinstance(budget,int) or isinstance(budget,bool) or budget<0:raise ValueError('Некорректный ресурс')
        key=hashlib.sha256(json.dumps({'ephemerides':offline,'gate':g,'node_budget':budget},sort_keys=True,allow_nan=False).encode()).hexdigest()
        total=len(offline['ephemerides']);sha=None;t=None;h=None
    else:
        t=float(req['t']);h=float(req.get('horizon',86400))
        if not all(math.isfinite(x) for x in (t,h,step)) or not 60<=h<=604800 or not 10<=step<=120:raise ValueError('Скрининг: горизонт до 7 сут, шаг 10–120 с, порог до 1000 км')
        cat,sha,_,meta=core.traffic_snapshot();total=len(cat)
        if req.get('sha')!=sha:raise ValueError('Каталог изменился; обновите снимок')
        key=hashlib.sha256(json.dumps({'t':t,'h':h,'g':g,'step':step,'sha':sha,'plan':plan},sort_keys=True,allow_nan=False).encode()).hexdigest()
        if plan is not None:
            parsed=[core.TrafficPlan(z) for z in plan['plans']] if isinstance(plan,dict) and 'plans' in plan else [core.TrafficPlan(plan)]
            if not parsed or any(abs(z.traffic_window[0]-t)>1e-5 or abs(z.traffic_window[1]-t-h)>1e-5 for z in parsed):raise ValueError('Эпохи плана и запроса не совпадают')
    with TRAFFIC_LOCK:
        if key in TRAFFIC_JOBS:return {'job':key,'status':TRAFFIC_JOBS[key]['status']}
        if any(z['status']=='RUNNING' for z in TRAFFIC_JOBS.values()):raise ValueError('Скрининг уже выполняется; получите его результат')
        while len(TRAFFIC_JOBS)>=4:TRAFFIC_JOBS.pop(next(iter(TRAFFIC_JOBS)))
        TRAFFIC_JOBS[key]={'status':'RUNNING','sha256':sha,'done':0,'total':total,'epoch':t,'horizon_s':h,'plan':plan is not None or offline is not None}
        def progress(done,total):
            with TRAFFIC_LOCK:TRAFFIC_JOBS[key].update({'done':done,'total':total})
        def run():
            try:
                if offline is not None:z=core.traffic_ephemerides(offline,g,node_budget=budget,progress=progress)
                else:
                    z=(core.traffic_plan_set(plan,cat,g,step,progress=progress) if 'plans' in plan else core.traffic_plan_review(plan,cat,g,step,progress=progress)) if plan is not None else core.traffic_screen(t,h,cat,g,step,progress=progress)
                    z['sha256']=sha;z['catalog_sources']={k:v for k,v in meta.items() if k!='membership'}
                with TRAFFIC_LOCK:TRAFFIC_JOBS[key].update({'status':'COMPLETE','done':TRAFFIC_JOBS[key]['total'],'result':z})
            except Exception as e:
                with TRAFFIC_LOCK:TRAFFIC_JOBS[key].update({'status':'FAILED','error':str(e)})
        threading.Thread(target=run,daemon=True,name='rso-catalog-screen').start()
        return {'job':key,'status':'RUNNING'}

# R65: one independent read-only public observation receiver. Never writes SIM state.
# PUI dictionary: https://iss-mimic.github.io/Mimic/ (NASA ISSLIVE via Lightstreamer).
LIVE_PUIS={}
def _live_group(group, items):
    for key,label,unit in items: LIVE_PUIS[key]=(group,label,unit)
_live_group('Время / ориентация', [('TIME_000001','GMT борта','raw'),('TIME_000002','Год',''),('USLAB000YAW','Рыскание','°'),('USLAB000PIT','Тангаж','°'),('USLAB000ROL','Крен','°'),('USLAB000039','Масса станции','кг'),('USLAB000ALT','Расчётная высота','км'),('USLAB000005','Гиродины в работе',''),('USLAB000017','Система отсчёта ориентации','raw')]+[(f'USLAB0000{18+j}','Кватернион LVLH '+str(j),'') for j in range(4)]+[(f'USLAB0000{32+j}','Вектор J2000 '+str(j), 'км' if j<3 else 'м/с') for j in range(6)])
_live_group('СЖО', [('USLAB000058','Давление Destiny','торр'),('USLAB000059','Температура Destiny','°C'),('USLAB000053','ppO₂ Destiny','торр'),('USLAB000054','ppN₂ Destiny','торр'),('USLAB000055','ppCO₂ Destiny','торр'),('NODE3000001','ppO₂ Tranquility','торр'),('NODE3000003','ppCO₂ Tranquility','торр'),('NODE3000005','Бак урины','%'),('NODE3000009','Бак чистой воды','ед. требуют сверки'),('NODE3000010','Состояние OGA','raw'),('NODE3000011','Производство O₂','lb/day'),('NODE3000006','Восстановление воды','raw')])
_live_group('Термоконтроль',[('USLAB000060','Охлаждение авионики Destiny','°C'),('USLAB000061','Охлаждение воздуха Destiny','°C'),('S1000001','Расход контур A','кг/ч'),('S1000002','Давление выхода насоса A','кПа'),('S1000003','Температура выхода A','°C'),('P1000001','Расход контур B','кг/ч'),('P1000002','Давление выхода насоса B','кПа'),('P1000003','Температура выхода B','°C'),('S0000001','Угол радиатора A','°'),('S0000002','Угол радиатора B','°')])
_live_group('Энергетика',[('S0000003','SARJ правый','°'),('S0000004','SARJ левый','°')]+[(prefix+suffix,label+' '+channel,unit) for prefix,chans in [('P400',('2A','4A')),('P600',('4B','2B')),('S400',('1A','3A'))] for channel, triples in zip(chans, [('0001','0002','0007'),('0004','0005','0008')]) for suffix,label,unit in zip(triples,('Напряжение привода','Ток привода','Угол BGA'),('В','А','°'))])
_live_group('Российский сегмент',[('RUSSEG000005','Курс: дальность','м'),('RUSSEG000006','Курс: скорость дальности','м/с'),('RUSSEG000009','Курс: захват цели','raw'),('RUSSEG000012','Признак стыковки','raw'),('RUSSEG000017','Порт Причал','raw'),('RUSSEG000020','Крюки','raw'),('RUSSEG000021','Режим ориентации СМ','raw'),('RUSSEG000022','Управление движением СМ','raw')])
# R66: verified public dictionary extensions, not availability claims.
_live_group('Энергетика',[(f'S600{suffix}',label+' '+ch,unit) for ch,triples in [('3B',('0001','0002','0007')),('1B',('0004','0005','0008'))] for suffix,label,unit in zip(triples,('Напряжение привода','Ток привода','Угол BGA'),('В','А','°'))])
_live_group('Canadarm2',[(f'CSASSRMS{i:03d}',name+' · измеренный угол','°') for i,name in enumerate(('SR','SY','SP','EP','WP','WY','WR'),4)]+[('CSASSRMS002','Место базы','raw'),('CSASSRMS003','Рабочая база','raw'),('CSASSRMS011','Груз на LEE','raw'),('CSAMT000001','Положение транспортера','см')])
_live_group('Российский сегмент',[(f'RUSSEG{i:06d}',label,'raw') for i,label in [(2,'Комплект Курс 1'),(3,'Комплект Курс 2'),(4,'Признак отказа Курс'),(8,'Доступность сигнала захвата'),(10,'Функциональный режим Курс'),(11,'Режим ожидания Курс'),(13,'Передний порт СМ'),(14,'Задний порт СМ'),(15,'Надирный порт СМ'),(16,'Надирный порт ФГБ'),(18,'Порт Рассвет'),(19,'Порт Поиск')]])
_live_group('Время / ориентация',[(f'USLAB0000{i}',f'Угловая скорость {a}','°/с') for i,a in zip(range(25,28),'XYZ')]+[('USLAB000102','Метка вектора состояния','raw')])
# Only catalog-confirmed physical meanings. Drive readings are not panel power.
LIVE_PUIS['USLAB000060']=('Термоконтроль','Температура теплоносителя авионики Destiny','°C')
LIVE_PUIS['USLAB000061']=('Термоконтроль','Температура теплоносителя воздуха Destiny','°C')
LIVE_PUIS['S1000002']=('Термоконтроль','Давление на выходе насоса A','кПа')
LIVE_PUIS['P1000002']=('Термоконтроль','Давление на выходе насоса B','кПа')
LIVE_PUIS['NODE3000006']=('СЖО','Состояние блока восстановления воды','raw')
LIVE_PUIS['RUSSEG000009']=('Российский сегмент','Курс-П: сигнал обнаружения цели','raw')
LIVE_PUIS['RUSSEG000017']=('Российский сегмент','Порт Причал: признак соединения','raw')
LIVE_LOCK=threading.RLock()
LIVE_RX={}
LIVE_LINK={'status':'NOT_STARTED','error':None}
LIVE_CLIENT=None
LIVE_STOP=threading.Event()
LIVE_ACQUISITION={}

# Runtime observation archive; not part of Atlas scientific memory or distribution.
LIVE_HISTORY_PATH=Path(os.environ.get('RSO_LIVE_HISTORY',str(ROOT/'data'/'iss_public_history.sqlite3')))
LIVE_HISTORY_RETENTION=7*86400
LIVE_HISTORY_MAX_ROWS=2000000
LIVE_HISTORY_LAST_PRUNE=0.
LIVE_HISTORY_ERROR=None
LIVE_GENERATION=0
LIVE_SESSION=os.urandom(16).hex() # unique across server restarts
LIVE_STATS={}
LIVE_DIAGNOSTICS={}
LIVE_SUBSCRIPTIONS={}
LIVE_ARCHIVE_QUEUE=queue.Queue(maxsize=16384)
LIVE_ARCHIVE_ASYNC=False
LIVE_ARCHIVE_DROPPED=0
LIVE_ARCHIVE_THREAD=None
LIVE_DIAGNOSTIC_THREAD=None

def _live_db():
    db=sqlite3.connect(str(LIVE_HISTORY_PATH),timeout=3)
    db.execute('PRAGMA journal_mode=WAL')
    db.execute('CREATE TABLE IF NOT EXISTS observation (seq INTEGER PRIMARY KEY, pui TEXT NOT NULL, received REAL NOT NULL, value TEXT, stamp TEXT, snapshot INTEGER, status TEXT, indicator TEXT, source_epoch REAL, quality TEXT, calibrated TEXT)')
    db.execute('CREATE INDEX IF NOT EXISTS obs_channel_time ON observation(pui,received,seq)')
    if 'connection' not in {r[1] for r in db.execute('PRAGMA table_info(observation)')}:
        try:db.execute('ALTER TABLE observation ADD COLUMN connection TEXT')
        except sqlite3.OperationalError:
            if 'connection' not in {r[1] for r in db.execute('PRAGMA table_info(observation)')}:raise
    db.execute('CREATE INDEX IF NOT EXISTS obs_time ON observation(received,seq)')
    db.execute('CREATE TABLE IF NOT EXISTS live_link_event (seq INTEGER PRIMARY KEY, received REAL NOT NULL, connection TEXT NOT NULL, status TEXT NOT NULL)')
    db.execute('CREATE INDEX IF NOT EXISTS link_time ON live_link_event(received,seq)')
    db.execute('CREATE TABLE IF NOT EXISTS live_channel_reset (seq INTEGER PRIMARY KEY, pui TEXT NOT NULL, received REAL NOT NULL, connection TEXT NOT NULL, reason TEXT NOT NULL)')
    db.execute('CREATE INDEX IF NOT EXISTS reset_channel_time ON live_channel_reset(pui,received,seq)')
    return db

def _live_archive_write(events):
    global LIVE_HISTORY_LAST_PRUNE,LIVE_HISTORY_ERROR
    try:
        with closing(_live_db()) as db,db:
            for kind,args in events:
                if kind=='link':db.execute('INSERT INTO live_link_event(received,connection,status) VALUES(?,?,?)',args)
                elif kind=='reset':db.execute('INSERT INTO live_channel_reset(pui,received,connection,reason) VALUES(?,?,?,?)',args)
                else:db.execute('INSERT INTO observation(pui,received,value,stamp,snapshot,status,indicator,source_epoch,quality,calibrated,connection) VALUES(?,?,?,?,?,?,?,?,?,?,?)',args)
            now=max(args[0] if kind=='link' else args[1] for kind,args in events)
            if now-LIVE_HISTORY_LAST_PRUNE>60:
                db.execute('DELETE FROM observation WHERE received<?',(now-LIVE_HISTORY_RETENTION,))
                db.execute('DELETE FROM observation WHERE seq <= COALESCE((SELECT seq FROM observation ORDER BY seq DESC LIMIT 1 OFFSET ?),0)',(LIVE_HISTORY_MAX_ROWS,))
                db.execute('DELETE FROM live_link_event WHERE received<?',(now-LIVE_HISTORY_RETENTION,))
                db.execute('DELETE FROM live_channel_reset WHERE received<?',(now-LIVE_HISTORY_RETENTION,))
                db.execute('DELETE FROM live_channel_reset WHERE seq<=COALESCE((SELECT seq FROM live_channel_reset ORDER BY seq DESC LIMIT 1 OFFSET 200000),0)')
                db.execute('DELETE FROM live_link_event WHERE seq<=COALESCE((SELECT seq FROM live_link_event ORDER BY seq DESC LIMIT 1 OFFSET 100000),0)')
                LIVE_HISTORY_LAST_PRUNE=now
        LIVE_HISTORY_ERROR=None
    except (OSError,sqlite3.Error) as e:
        LIVE_HISTORY_ERROR=str(e)[:200]
        return False
    return True

def _live_archive_submit(kind,args):
    global LIVE_ARCHIVE_DROPPED
    if not LIVE_ARCHIVE_ASYNC:return _live_archive_write([(kind,args)]) # deterministic offline qualification
    try:LIVE_ARCHIVE_QUEUE.put_nowait((kind,args));return True
    except queue.Full:LIVE_ARCHIVE_DROPPED+=1;return False

def _live_archive_worker():
    global LIVE_ARCHIVE_DROPPED
    while not LIVE_STOP.is_set() or not LIVE_ARCHIVE_QUEUE.empty():
        try:batch=[LIVE_ARCHIVE_QUEUE.get(timeout=.25)]
        except queue.Empty:continue
        while len(batch)<256:
            try:batch.append(LIVE_ARCHIVE_QUEUE.get_nowait())
            except queue.Empty:break
        if not _live_archive_write(batch):LIVE_ARCHIVE_DROPPED+=len(batch)
        for _ in batch:LIVE_ARCHIVE_QUEUE.task_done()

def live_archive_start():
    global LIVE_ARCHIVE_ASYNC,LIVE_ARCHIVE_THREAD
    if LIVE_ARCHIVE_THREAD and LIVE_ARCHIVE_THREAD.is_alive():return
    LIVE_ARCHIVE_ASYNC=True
    LIVE_ARCHIVE_THREAD=threading.Thread(target=_live_archive_worker,daemon=True,name='iss-history-writer');LIVE_ARCHIVE_THREAD.start()

def _live_invalidate_channel(key,reason):
    if key in LIVE_RX:LIVE_RX[key]['generation']=-1
    _live_archive_submit('reset',(key,time.time(),LIVE_SESSION+':'+str(LIVE_GENERATION),reason))

def live_restore_last():
    # Cache only; never join old connection to the current session.
    if not LIVE_HISTORY_PATH.exists():return
    try:
        with closing(_live_db()) as db:
            for key in LIVE_PUIS:
                r=db.execute("SELECT value,stamp,received,snapshot,status,indicator,calibrated FROM observation WHERE pui=? AND received>=? AND (COALESCE(value,'')<>'' OR COALESCE(calibrated,'')<>'') ORDER BY received DESC,seq DESC LIMIT 1",(key,time.time()-LIVE_HISTORY_RETENTION)).fetchone()
                if r:
                    v=dict(zip(('value','source_time','received','snapshot','status','indicator','calibrated'),r));v.update(generation=-1,changed=v['received'],archived=v['received']);LIVE_RX.setdefault(key,v)
    except (OSError,sqlite3.Error) as e:LIVE_DIAGNOSTICS['restore']={'status':'ERROR','detail':str(e)[:200]}

def live_set_link(status,received=None,error=None):
    global LIVE_GENERATION
    now=time.time() if received is None else float(received)
    with LIVE_LOCK:
        old=LIVE_LINK['status']
        if status.startswith('CONNECTED:') and not old.startswith('CONNECTED:'):LIVE_GENERATION+=1
        LIVE_LINK['status']=status
        if error is not None:LIVE_LINK['error']=str(error)[:240]
        elif status.startswith('CONNECTED:'):LIVE_LINK['error']=None
        if old!=status:_live_archive_submit('link',(now,LIVE_SESSION+':'+str(LIVE_GENERATION),status))

def _live_num(v):
    try:
        x=float(v);return x if math.isfinite(x) else None
    except (ValueError,TypeError,OverflowError):return None

def _live_clock(now):
    # Catalog clock and year must independently agree with the documented
    # fractional-hours/DOY interpretation. No inferred year from local clock.
    if not LIVE_LINK['status'].startswith('CONNECTED:'):return None
    clock=LIVE_RX.get('TIME_000001');year=LIVE_RX.get('TIME_000002')
    if not clock or not year or clock['snapshot'] or clock['generation']!=LIVE_GENERATION or year['generation']!=LIVE_GENERATION:return None
    try:
        y=int(year.get('calibrated') or year['value']); c=datetime.strptime(str(y)+'/'+(clock.get('calibrated') or clock['value']),'%Y/%j/%H:%M:%S').replace(tzinfo=timezone.utc)
        if c.year!=y:return None
        base=datetime(y,1,1,tzinfo=timezone.utc).timestamp()-86400
        if abs(base+3600*float(clock['source_time'])-c.timestamp())>2:return None
        if not -5<=now-c.timestamp()<=120 or now-clock['received']>120:return None
        if clock.get('status')!='24':return None
        return base,y
    except (TypeError,ValueError,OverflowError):return None

def _live_epoch(stamp,anchor):
    if anchor is None:return None
    x=_live_num(stamp)
    if x is None:return None
    base,y=anchor
    t=base+3600*x
    try:
        return t if datetime.fromtimestamp(t,timezone.utc).year==y else None
    except (ValueError,OverflowError,OSError):return None

def _live_row(key,v,now,link,anchor):
    group,label,unit=LIVE_PUIS[key]; age=None if not v else max(0.,now-v['received'])
    epoch=_live_epoch(v.get('source_time'),anchor) if v else None
    lag=now-epoch if epoch is not None else None
    present=bool(v and (v.get('value') not in (None,'') or v.get('calibrated') not in (None,'')))
    sensor='NO_DATA' if not present else 'CLASS_24' if v.get('status')=='24' else 'STATUS_UNKNOWN' if not v.get('status') else 'STATUS_UNQUALIFIED'
    timing='NO_DATA' if not present else 'LINK_LOST' if not link['status'].startswith('CONNECTED:') or v['generation']!=LIVE_GENERATION else 'STALE_RX' if age>120 else 'SNAPSHOT' if v['snapshot'] else 'RECEIVED_UNVERIFIED_TIME' if lag is None else 'STALE_SOURCE' if lag>120 or lag< -5 else 'SOURCE_CLOCK_ALIGNED'
    quality=timing if timing!='SOURCE_CLOCK_ALIGNED' or sensor=='CLASS_24' else sensor
    calibrated=_live_num(v.get('calibrated')) if v else None
    numeric=calibrated if v and v.get('calibrated') not in (None,'') else _live_num(v.get('value')) if v else None
    if unit in ('raw','ед. требуют сверки'):numeric=None
    last=v.get('last_nonempty') if v else None
    display_numeric=numeric;display_age=age
    if numeric is None and last and unit not in ('raw','ед. требуют сверки'):
        display_numeric=_live_num(last['calibrated'] if last['calibrated'] not in (None,'') else last['value']);display_age=max(0.,now-last['received'])
        if display_numeric is not None:quality='LAST_KNOWN_NO_VALUE'
    return {'id':key,'group':group,'label':label,'unit':unit,'quality':quality,'display_numeric':display_numeric,'display_age_s':display_age,'timing_quality':timing,'sensor_quality':sensor,'usable_for_math':quality=='SOURCE_CLOCK_ALIGNED' and numeric is not None,'age_s':age,'source_epoch':epoch,'source_age_s':lag,'numeric_field':'CalibratedData' if v and v.get('calibrated') not in (None,'') else 'Value','numeric':numeric,**(v or {})}


def live_receive(key,value,source_time,snapshot=False,received=None,status=None,indicator=None,calibrated=None):
    global LIVE_HISTORY_LAST_PRUNE,LIVE_HISTORY_ERROR
    if key not in LIVE_PUIS:return
    now=time.time() if received is None else float(received)
    if not math.isfinite(now):return
    raw=None if value is None else str(value)[:256]; stamp=None if source_time is None else str(source_time)[:128]
    calibrated=None if calibrated is None else str(calibrated)[:256]
    status=None if status is None else str(status)[:64];indicator=None if indicator is None else str(indicator)[:64]
    with LIVE_LOCK:
        stats=LIVE_STATS.setdefault(key,{'updates':0,'snapshots':0,'aligned':0,'last_receive':None,'latency_min_s':None,'latency_max_s':None})
        stats['updates']+=1;stats['snapshots']+=int(snapshot);stats['last_receive']=now
        if raw not in (None,'') or calibrated not in (None,''):stats['value_updates']=stats.get('value_updates',0)+1
        candidate=_live_num(calibrated if calibrated not in (None,'') else raw)
        if candidate is not None and LIVE_PUIS[key][2] not in ('raw','ед. требуют сверки'):
            stats['numeric_updates']=stats.get('numeric_updates',0)+1
            if not snapshot:stats['numeric_non_snapshot']=stats.get('numeric_non_snapshot',0)+1
        previous=LIVE_RX.get(key)
        changed=not previous or any(previous.get(k)!=v for k,v in [('source_time',stamp),('value',raw),('status',status),('indicator',indicator),('calibrated',calibrated),('snapshot',bool(snapshot)),('generation',LIVE_GENERATION)])
        LIVE_RX[key]={'value':raw,'source_time':stamp,'received':now,'changed':now if changed else previous['changed'],'snapshot':bool(snapshot),'status':status,'indicator':indicator,'calibrated':calibrated,'generation':LIVE_GENERATION}
        if candidate is None and previous:
            previous_numeric=_live_num(previous.get('calibrated') if previous.get('calibrated') not in (None,'') else previous.get('value'))
            last=previous.get('last_nonempty') if previous_numeric is None else {k:previous.get(k) for k in ('value','calibrated','received')}
            if last:LIVE_RX[key]['last_nonempty']=last
        # Preserve event-time evidence as received, never retroactively label replay as live.
        row=_live_row(key,LIVE_RX[key],now,LIVE_LINK,_live_clock(now))
        if row['quality']=='SOURCE_CLOCK_ALIGNED':
            lag=row['source_age_s'];stats['aligned']+=1
            stats['latency_min_s']=lag if stats['latency_min_s'] is None else min(lag,stats['latency_min_s'])
            stats['latency_max_s']=lag if stats['latency_max_s'] is None else max(lag,stats['latency_max_s'])
        # Also retain receipt heartbeats on a bounded cadence; old rows remain readable.
        if changed or now-previous.get('archived',previous['received'])>=30:
            LIVE_RX[key]['archived']=now
            if not _live_archive_submit('observation',(key,now,raw,stamp,int(snapshot),status,indicator,row['source_epoch'],row['quality'],calibrated,LIVE_SESSION+':'+str(LIVE_GENERATION))):LIVE_RX[key].pop('archived',None)
        else:LIVE_RX[key]['archived']=previous.get('archived',previous['received'])

def live_history(key,start,stop,limit=500):
    if key not in LIVE_PUIS or not all(math.isfinite(x) for x in (start,stop)) or not 0<=stop-start<=LIVE_HISTORY_RETENTION or not 1<=limit<=2000:raise ValueError('Некорректный диапазон истории')
    if not LIVE_HISTORY_PATH.exists():return {'id':key,'rows':[],'truncated':False,'scope':'REPLAY · archived receipts, not live'}
    with closing(_live_db()) as db, db:
        rows=db.execute('SELECT received,value,stamp,snapshot,status,indicator,source_epoch,quality,calibrated FROM observation WHERE pui=? AND received BETWEEN ? AND ? ORDER BY received DESC,seq DESC LIMIT ?',(key,start,stop,limit+1)).fetchall()
    return {'id':key,'rows':[dict(zip(('received','value','source_time','snapshot','status','indicator','source_epoch','quality_at_receipt','calibrated'),r)) for r in reversed(rows[:limit])],'truncated':len(rows)>limit,'scope':'REPLAY · archived receipts, not live'}

def live_snapshot(now=None):
    now=time.time() if now is None else float(now)
    with LIVE_LOCK:
        link=dict(LIVE_LINK); anchor=_live_clock(now);rows=[_live_row(key,LIVE_RX.get(key),now,link,anchor) for key in LIVE_PUIS]
        # Form a coherent attitude observation, not a rotation of an uncalibrated GLB.
        lookup={r['id']:r for r in rows}
        q=[lookup[f'USLAB0000{i}'] for i in range(18,22)]
        coherent=all(r['quality']=='SOURCE_CLOCK_ALIGNED' and r['numeric'] is not None for r in q) and max(r['source_epoch'] for r in q)-min(r['source_epoch'] for r in q)<=1
        norm=math.hypot(*(r['numeric'] for r in q)) if coherent else None
        attitude={'components':[r['numeric'] for r in q] if coherent else None,'norm':norm if norm is not None and math.isfinite(norm) else None,'status':'COHERENT_UNREGISTERED' if norm is not None and abs(norm-1)<=.001 else 'UNAVAILABLE_OR_INVALID','frame':'LVLH; component order/GLB registration not qualified'}
        acq=dict(LIVE_ACQUISITION);diag=dict(LIVE_DIAGNOSTICS);subs={k:dict(v) for k,v in LIVE_SUBSCRIPTIONS.items()}
    z={'source':'NASA ISSLIVE / Lightstreamer','server_utc':now,'link':link,'clock_aligned':anchor is not None,'channels':rows,'attitude':attitude,'history_error':LIVE_HISTORY_ERROR,'acquisition':acq,'diagnostics':diag,'subscriptions':subs,'archive_queue':{'pending':LIVE_ARCHIVE_QUEUE.qsize(),'dropped':LIVE_ARCHIVE_DROPPED},'scope':'Read-only public subset. Source clock consistency is not sensor calibration or flight telemetry certification.'}
    z['geometry_attitude']=live_attitude_geometry(z)
    return z


def live_frame(epoch):
    """Causal as-of reconstruction, not live state and not interpolation."""
    now=time.time()
    if not math.isfinite(epoch) or not now-LIVE_HISTORY_RETENTION<=epoch<=now+1:raise ValueError('REPLAY: эпоха вне локального окна хранения')
    selected={};resets={};coverage=None;connection=None;link_status=None
    if LIVE_HISTORY_PATH.exists():
        with closing(_live_db()) as db, db:
            # Establish one read snapshot, including connection identity, for every channel.
            db.execute('BEGIN')
            coverage=db.execute('SELECT MIN(received),MAX(received) FROM observation').fetchone()
            c=db.execute('SELECT connection,status FROM live_link_event WHERE received<=? ORDER BY received DESC,seq DESC LIMIT 1',(epoch,)).fetchone()
            connection,link_status=c if c else (None,None)
            for key in LIVE_PUIS:
                x=db.execute('SELECT received,value,stamp,snapshot,status,indicator,source_epoch,quality,calibrated,connection FROM observation WHERE pui=? AND received<=? ORDER BY received DESC,seq DESC LIMIT 1',(key,epoch)).fetchone()
                if x:selected[key]=x
                reset=db.execute('SELECT received FROM live_channel_reset WHERE pui=? AND received<=? ORDER BY received DESC,seq DESC LIMIT 1',(key,epoch)).fetchone()
                if reset:resets[key]=reset[0]
    rows=[]
    for key,(group,label,unit) in LIVE_PUIS.items():
        x=selected.get(key);r={'id':key,'group':group,'label':label,'unit':unit,'quality':'REPLAY_NO_DATA','numeric':None}
        if x:
            r.update(dict(zip(('received','value','source_time','snapshot','status','indicator','source_epoch','quality_at_receipt','calibrated','connection'),x)))
            r['receipt_age_s']=epoch-x[0];r['source_age_s']=None if x[6] is None else epoch-x[6]
            r['quality']='REPLAY_UNKNOWN_CONNECTION' if connection is None or x[9] is None else 'REPLAY_LINK_LOST' if not link_status.startswith('CONNECTED:') else 'REPLAY_OTHER_CONNECTION' if x[9]!=connection else 'REPLAY_STALE' if epoch-x[0]>120 or x[6] is not None and not 0<=epoch-x[6]<=120 else 'REPLAY_ALIGNED_AT_RECEIPT' if x[7]=='SOURCE_CLOCK_ALIGNED' else 'REPLAY_'+x[7]
            if unit not in ('raw','ед. требуют сверки'):
                r['numeric']=_live_num(x[8] if x[8] not in (None,'') else x[1])
            # Earlier R68 records lack a separate sensor gate. Never promote them.
            if key in resets and resets[key]>=x[0]:r['quality']='REPLAY_SUBSCRIPTION_RESET'
            if r['quality']=='REPLAY_ALIGNED_AT_RECEIPT' and x[4]!='24':r['quality']='REPLAY_STATUS_UNQUALIFIED'
        rows.append(r)
    ar=[{**r,'quality':'SOURCE_CLOCK_ALIGNED' if r['quality']=='REPLAY_ALIGNED_AT_RECEIPT' else r['quality']} for r in rows]
    attitude=live_attitude_geometry({'channels':ar})
    return {'epoch':epoch,'coverage':coverage,'link_status_at_receipt':link_status,'channels':rows,'geometry_attitude':attitude,'scope':'REPLAY · causal last archived receipt and last recorded link transition; no proof of link continuity between records or after process exit, no interpolation.'}

# R70: instrument evidence. These are bindings already present in the R69 UI, not new subscriptions.
LIVE_PRIMARY_INSTRUMENTS=(
    ('Давление Destiny','USLAB000058'),('ppO₂ Destiny','USLAB000053'),
    ('ppCO₂ Destiny','USLAB000055'),('Температура Destiny','USLAB000059'),
    ('Высота по борту','USLAB000ALT'),('Дальность Курс','RUSSEG000005'),
    ('Скорость Курс','RUSSEG000006'),('Рыскание','USLAB000YAW'),
    ('Тангаж','USLAB000PIT'),('Крен','USLAB000ROL'))

def live_channel_audit():
    with LIVE_LOCK:
        z=live_snapshot();stats={k:dict(v) for k,v in LIVE_STATS.items()}
    lookup={r['id']:r for r in z['channels']}
    def count(field):return sum(v.get(field,0)>0 for v in stats.values())
    def instrument(label,key):
        r=lookup[key];v=stats.get(key,{})
        return {'label':label,'id':key,'unit':r['unit'],'quality':r['quality'],
                'display_available':r['display_numeric'] is not None,'display_numeric':r['display_numeric'],
                'current_math':r['usable_for_math'],'received_numeric':v.get('numeric_updates',0),
                'non_snapshot_numeric':v.get('numeric_non_snapshot',0),'display_age_s':r['display_age_s']}
    groups={}
    for r in z['channels']:
        g=groups.setdefault(r['group'],{'channels':0,'display_numeric':0,'non_snapshot_numeric':0,'current_math':0})
        g['channels']+=1;g['display_numeric']+=int(r['display_numeric'] is not None)
        g['non_snapshot_numeric']+=int(stats.get(r['id'],{}).get('numeric_non_snapshot',0)>0)
        g['current_math']+=int(r['usable_for_math'])
    current=sum(r['usable_for_math'] for r in z['channels'])
    return {'server_utc':z['server_utc'],'link':z['link'],'clock_aligned':z['clock_aligned'],
            'subscribed':len(LIVE_PUIS),'diagnostics':z['diagnostics'],'subscriptions':z['subscriptions'],
            'accepted_subscriptions':sum(x.get('status')=='ACCEPTED' for x in z['subscriptions'].values()),
            'archive_queue':z['archive_queue'],'received_channels':count('value_updates'),'event_channels':len(stats),
            'numeric_channels':count('numeric_updates'),'non_snapshot_numeric_channels':count('numeric_non_snapshot'),
            'payload_numeric_channels':sum(k not in ('TIME_000001','TIME_000002') and v.get('numeric_updates',0)>0 for k,v in stats.items()),
            'payload_non_snapshot_channels':sum(k not in ('TIME_000001','TIME_000002') and v.get('numeric_non_snapshot',0)>0 for k,v in stats.items()),
            'aligned_channels':count('aligned'),'current_math_channels':current,
            'payload_current_math_channels':sum(r['usable_for_math'] and r['id'] not in ('TIME_000001','TIME_000002') for r in z['channels']),
            'display_numeric_channels':sum(r['display_numeric'] is not None for r in z['channels']),
            'instrument_coverage':[instrument(label,key) for label,key in LIVE_PRIMARY_INSTRUMENTS],
            'unobserved_primary':['Суммарный запас энергии','Суммарная солнечная генерация','Суммарный теплоотвод'],
            'group_coverage':groups,'geometry_attitude':z['geometry_attitude'],
            'channels':[{'id':r['id'],'label':r['label'],'unit':r['unit'],'quality':r['quality'],'source_age_s':r['source_age_s'],
                         'display_available':r['display_numeric'] is not None,'current_math':r['usable_for_math'],
                         **stats.get(r['id'],{'updates':0,'snapshots':0,'aligned':0})} for r in z['channels']],
            'scope':'Receipt counters are not evidence of fresh measurements. Snapshots, raw codes, display and current mathematical admission are separate. No upstream values fabricated.'}

@functools.lru_cache(maxsize=1)
def live_geometry_registration():
    raw=(ROOT/'web/assets/iss.glb').read_bytes();digest=hashlib.sha256(raw).hexdigest()
    meta=json.loads((ROOT/'web/assets/iss.json').read_text())
    if digest!=meta['sha256']:raise ValueError('GLB registration hash mismatch')
    if raw[:4]!=b'glTF' or struct.unpack_from('<I',raw,4)[0]!=2:raise ValueError('GLB format')
    length,kind=struct.unpack_from('<II',raw,12)
    if kind!=0x4e4f534a:raise ValueError('GLB JSON')
    d=json.loads(raw[20:20+length]);nodes=d['nodes'];parents={}
    for i,n in enumerate(nodes):
        for c in n.get('children',[]):
            if c in parents:raise ValueError('GLB multiple parent')
            parents[c]=i
    def pos(i):
        # Landmarks used below have translation-only ancestor chains.
        p=[0.,0.,0.];seen=set()
        while i is not None:
            if i in seen:raise ValueError('GLB cycle')
            seen.add(i);n=nodes[i]
            if 'matrix' in n or n.get('rotation',[0,0,0,1])!=[0,0,0,1] or n.get('scale',[1,1,1])!=[1,1,1]:raise ValueError('Landmark transform changed')
            p=[a+b for a,b in zip(p,n.get('translation',[0,0,0]))];i=parents.get(i)
        return p
    markers={str(i):{'name':nodes[i]['name'],'position':pos(i)} for i in [22,95,67,79,109,80]}
    def delta(a,b):return [x-y for x,y in zip(markers[str(a)]['position'],markers[str(b)]['position'])]
    f=delta(95,22);star=delta(67,79);nadir=delta(109,80)
    # Dominant signed landmark directions, not a flight metrology certificate.
    directions_ok=f[2]>10 and abs(f[2])>4*max(abs(f[0]),abs(f[1])) and star[0]<-10 and abs(star[0])>4*max(abs(star[1]),abs(star[2])) and nadir[1]<-2
    targets=[('S0000003',60),('S0000004',75),('S4000007',54),('S4000008',55),('S6000007',56),('S6000008',57),('P4000007',72),('P4000008',73),('P6000007',69),('P6000008',70),('S0000001',53),('S0000002',68)]
    # BGA pair ordering is intentionally NOT asserted: two candidate nodes per truss.
    joints=[{'channel':k,'candidate_nodes':([i] if j<2 else sorted([i,i+1 if j%2==0 else i-1]) if j<10 else [i]),'status':'OPEN_ZERO_SIGN_AXIS'} for j,(k,i) in enumerate(targets)]
    joints.extend({'channel':f'CSASSRMS{i:03d}','candidate_nodes':list(range(44,52)),'status':'OPEN_BASE_JOINT_ORDER_ZERO'} for i in range(4,11))
    return {'sha256':digest,'nodes':len(nodes),'root_nodes':d['scenes'][d.get('scene',0)]['nodes'],'markers':markers,'directions_ok':directions_ok,'body_to_gltf_columns':[[0,0,1],[-1,0,0],[0,-1,0]] if directions_ok else None,'status':'GEOMETRIC_LANDMARKS_ONLY' if directions_ok else 'OPEN','joints':joints,'scope':'Historical GLB; named landmarks infer forward/starboard/nadir. Joint pivots, signs, zero offsets and flight configuration remain unqualified.'}

def live_attitude_geometry(z):
    # A YPR cross-check resolves scalar-order/active-passive ambiguity only when the
    # public reference frame is explicitly LVLH, and all values are co-temporal.
    r={x['id']:x for x in z['channels']};ids=[f'USLAB0000{i}' for i in range(18,22)]+['USLAB000YAW','USLAB000PIT','USLAB000ROL','USLAB000017']
    a=[r[k] for k in ids];result={'status':'OPEN_ATTITUDE_EVIDENCE'}
    if not all(x['quality']=='SOURCE_CLOCK_ALIGNED' for x in a) or any(x['numeric'] is None for x in a[:-1]):return result
    if max(x['source_epoch'] for x in a)-min(x['source_epoch'] for x in a)>1:return {'status':'OPEN_ATTITUDE_ASYNC'}
    frame=str(a[-1].get('calibrated') or a[-1].get('value') or '').strip().upper()
    if frame not in ('LVLH','LOCAL VERTICAL LOCAL HORIZONTAL','LOCAL VERTICAL/LOCAL HORIZONTAL'):return {'status':'OPEN_ATTITUDE_REFERENCE','raw_reference':frame}
    q=[x['numeric'] for x in a[:4]];n=math.hypot(*q)
    if abs(n-1)>.001:return {'status':'OPEN_ATTITUDE_NORM'}
    q=[x/n for x in q];yaw,pitch,roll=[math.radians(x['numeric']) for x in a[4:7]]
    cy,sy=math.cos(yaw/2),math.sin(yaw/2);cp,sp=math.cos(pitch/2),math.sin(pitch/2);cr,sr=math.cos(roll/2),math.sin(roll/2)
    ref=[sr*cp*cy-cr*sp*sy,cr*sp*cy+sr*cp*sy,cr*cp*sy-sr*sp*cy,cr*cp*cy+sr*sp*sy]
    candidates=[]
    for name,p in [('scalar_first',q[1:]+q[:1]),('scalar_last',q)]:
        for inv in (False,True):
            k=[-x for x in p[:3]]+p[3:] if inv else p
            angle=math.degrees(2*math.acos(min(1.,abs(sum(x*y for x,y in zip(ref,k))))))
            candidates.append((angle,name+('_inverse' if inv else ''),k))
    candidates.sort(key=lambda x:x[0]);best=candidates[0]
    if best[0]>.25:return {'status':'OPEN_ATTITUDE_DISAGREEMENT','minimum_error_deg':best[0]}
    return {'status':'YPR_CROSSCHECK_PREVIEW','quaternion_xyzw':ref,'epoch':min(x['source_epoch'] for x in a),'minimum_error_deg':best[0],'matching_conventions':[x[1] for x in candidates if x[0]<=.25],'scope':'Nominal LVLH YPR reconstruction cross-checked against quaternion; convention/calibration not flight certified.'}

def live_vector_comparison(z=None,raw=None):
    z=live_snapshot() if z is None else z;rows={x['id']:x for x in z['channels']}
    a=[rows[f'USLAB0000{i}'] for i in range(32,38)];tag=rows['USLAB000102'];allrows=a+[tag]
    if not all(x['quality']=='SOURCE_CLOCK_ALIGNED' for x in allrows) or any(x['numeric'] is None for x in a):return {'status':'OPEN_VECTOR6_MISSING'}
    if max(x['source_epoch'] for x in allrows)-min(x['source_epoch'] for x in allrows)>1:return {'status':'OPEN_VECTOR6_ASYNC'}
    try:
        text=tag.get('calibrated') or tag.get('value') or '';d=datetime.fromisoformat(text.replace('Z','+00:00'))
        if 'T' not in text or d.utcoffset()!=timedelta(0) or abs(d.timestamp()-tag['source_epoch'])>120:raise ValueError('UTC tag')
        epoch=d.timestamp()
    except (ValueError,TypeError,OverflowError):return {'status':'OPEN_VECTOR6_EPOCH'}
    r=[x['numeric'] for x in a[:3]];v=[x['numeric']/1000 for x in a[3:]]
    if not 6300<math.hypot(*r)<10000 or not 0<math.hypot(*v)<15:return {'status':'OPEN_VECTOR6_RANGE'}
    try:o=core.nasa_oem_parse((ROOT/'data/iss_nasa.oem').read_bytes() if raw is None else raw)
    except (ValueError,OSError,KeyError,UnicodeError) as e:return {'status':'OPEN_OEM','detail':str(e)[:200]}
    # Exact tabular epoch only, no invented interpolation or extrapolation across maneuvers.
    sample=min(o['samples'],key=lambda x:abs(x[0]-epoch));dt=sample[0]-epoch
    if abs(dt)>1e-6:return {'status':'OPEN_NO_COMMON_OEM_EPOCH','nearest_offset_s':dt}
    dr=[x-y for x,y in zip(r,sample[1])];dv=[x-y for x,y in zip(v,sample[2])]
    return {'status':'SAME_NOMINAL_FRAME_ESTIMATES','epoch':epoch,'delta_r_km':dr,'delta_v_km_s':dv,'position_norm_km':math.hypot(*dr),'velocity_norm_km_s':math.hypot(*dv),'oem_sha256':o['sha256'],'oem_created':o['created'],'scope':'J2000 vs EME2000 nominal axes; two propagated estimates, exact tabular epoch; frame realization/bias and independent truth not qualified.'}

def live_orbit_comparison(snapshot=None):
    z=live_snapshot() if snapshot is None else snapshot
    rows={r['id']:r for r in z['channels']}
    q=[rows[f'USLAB0000{i}'] for i in range(32,35)];tag=rows['USLAB000102']
    if not all(r['quality']=='SOURCE_CLOCK_ALIGNED' and r['numeric'] is not None for r in q) or tag['quality']!='SOURCE_CLOCK_ALIGNED':return {'status':'OPEN_NO_COHERENT_VECTOR'}
    if max(r['source_epoch'] for r in q+[tag])-min(r['source_epoch'] for r in q+[tag])>1:return {'status':'OPEN_ASYNCHRONOUS_VECTOR'}
    raw=tag.get('calibrated') or tag.get('value') or ''
    # Unknown numeric spacecraft time tags are deliberately not interpreted.
    try:
        t=datetime.fromisoformat(raw.replace('Z','+00:00'))
        if t.utcoffset()!=timedelta(0) or 'T' not in raw:raise ValueError('explicit UTC required')
        epoch=t.timestamp()
        if abs(epoch-tag['source_epoch'])>120:raise ValueError('vector epoch differs from source time')
    except (ValueError,TypeError,OverflowError):return {'status':'OPEN_STATE_TIME_TAG','raw_time_tag':raw}
    r=math.hypot(*(x['numeric'] for x in q))
    if not 6300<r<10000:return {'status':'OPEN_VECTOR_RANGE'}
    try:
        cat=core.load_gp();sat=cat[25544][1];p,_=core.gp_propagate(sat,epoch)
    except (ValueError,OSError,ImportError,KeyError) as e:return {'status':'OPEN_GP_UNAVAILABLE','detail':str(e)[:200]}
    gp=math.sqrt(sum(x*x for x in p))
    return {'status':'ESTIMATE_COMPARISON_ONLY','epoch':epoch,'telemetry_propagated_radius_km':r,'sgp4_radius_km':gp,'radial_difference_km':r-gp,'gp_epoch':core.gp_epoch(sat),'scope':'Two propagated geocentric radii at explicit UTC; not full vector error, not independent GPS, not a sensor diagnosis.'}

def live_atlas_research():
    z=live_snapshot();comparison=live_vector_comparison(z)
    if comparison['status']!='SAME_NOMINAL_FRAME_ESTIMATES':
        return {'status':'OPEN_OBSERVATION_EVIDENCE','comparison':comparison,'scope':'No native discovery invoked without a qualified observation and common OEM epoch.'}
    evidence={r['id']:{k:r.get(k) for k in ('numeric','source_epoch','received','quality','status','value','calibrated')} for r in z['channels'] if r['id'] in [f'USLAB0000{i}' for i in range(32,38)]+['USLAB000102']}
    receipt=core.atlas_execute(comparison['epoch'],'engineering_research',{'live_pair_geometry':True,'action_budget':8,'monomial_budget':150})
    # Native receipt is conditional geometry; observations are retained solely for independent comparison, not discovery or fitting.
    return {'status':'PASS_SCOPED_OBSERVATION_COMPARISON','comparison':comparison,'observation_evidence':evidence,'native':receipt,'scope':'Rotation-only invariant research; independent observed/OEM comparison, no fitted physical laws, no commit.'}

def live_network_diagnostics():
    host='push.lightstreamer.com'
    try:
        socket.getaddrinfo(host,443,type=socket.SOCK_STREAM);LIVE_DIAGNOSTICS['dns']={'status':'PASS'}
    except OSError as e:
        LIVE_DIAGNOSTICS['dns']={'status':'FAIL','detail':str(e)[:200]};LIVE_DIAGNOSTICS['tls']={'status':'NOT_TESTED'};return
    try:
        with socket.create_connection((host,443),timeout=5) as conn:
            with ssl.create_default_context().wrap_socket(conn,server_hostname=host) as tls:LIVE_DIAGNOSTICS['tls']={'status':'PASS','protocol':tls.version()}
    except (OSError,ssl.SSLError) as e:LIVE_DIAGNOSTICS['tls']={'status':'FAIL','detail':str(e)[:200]}

def live_start():
    global LIVE_CLIENT,LIVE_DIAGNOSTIC_THREAD
    LIVE_DIAGNOSTIC_THREAD=threading.Thread(target=live_network_diagnostics,daemon=True,name='iss-dns-tls');LIVE_DIAGNOSTIC_THREAD.start()
    try:
        from lightstreamer.client import LightstreamerClient, Subscription, ClientListener, SubscriptionListener
    except (ImportError,OSError) as e:
        LIVE_DIAGNOSTICS['sdk']={'status':'MISSING_OR_UNLOADABLE','detail':str(e),'python':sys.executable,'version':sys.version.split()[0]}
        live_set_link('SDK_MISSING',error='bash START_RSO.command --setup-live');return
    LIVE_DIAGNOSTICS['sdk']={'status':'READY','python':sys.executable,'version':sys.version.split()[0]}
    class CL(ClientListener):
        def onStatusChange(self,status):
            live_set_link(str(status))
        def onServerError(self,code,message):
            with LIVE_LOCK:LIVE_DIAGNOSTICS['server']={'status':'ERROR','code':code,'detail':str(message)[:240]}
    active_subscriptions={}
    class SL(SubscriptionListener):
        def __init__(self,name,fields):self.name=name;self.fields=fields;self.sub=None
        def onItemUpdate(self,u):
            if active_subscriptions.get(self.name) is not self:return
            get=lambda k:u.getValue(k) if k in self.fields else None
            try:
                # Explicit identity check: never attribute another item to this instrument.
                if u.getItemName()!=self.name:raise ValueError('unexpected item identity')
                live_receive(self.name,get('Value'),get('TimeStamp'),u.isSnapshot(),status=get('Status.Class'),indicator=get('Status.Indicator'),calibrated=get('CalibratedData'))
                with LIVE_LOCK:LIVE_SUBSCRIPTIONS[self.name]['received']+=1
            except Exception as e:
                with LIVE_LOCK:
                    q=LIVE_SUBSCRIPTIONS[self.name];q['callback_errors']=q.get('callback_errors',0)+1;q['callback_error']=str(e)[:240]
                    _live_invalidate_channel(self.name,'CALLBACK_ERROR')
        def onSubscriptionError(self,code,message):
            if active_subscriptions.get(self.name) is not self:return
            with LIVE_LOCK:
                LIVE_SUBSCRIPTIONS[self.name].update(status='REJECTED',code=code,error=str(message)[:240])
                _live_invalidate_channel(self.name,'REJECTED')
            # R70: finite schema descent 5 -> 4 -> 2. Minimal schema can display
            # a measurement but cannot qualify its sensor status. No retry on denial.
            fallback=(['TimeStamp','Value','Status.Class','Status.Indicator'] if 'CalibratedData' in self.fields else ['TimeStamp','Value'] if 'Status.Class' in self.fields else None)
            if code in (22,23) and fallback is not None:
                try:
                    c.unsubscribe(self.sub);subscribe(self.name,fallback)
                except Exception as e:
                    with LIVE_LOCK:LIVE_SUBSCRIPTIONS[self.name].update(status='REJECTED',error=str(e)[:240])
        def onSubscription(self):
            if active_subscriptions.get(self.name) is not self:return
            with LIVE_LOCK:
                LIVE_SUBSCRIPTIONS[self.name].update(status='ACCEPTED',error=None)
                _live_invalidate_channel(self.name,'ACCEPTED_NEW_SUBSCRIPTION')
        def onUnsubscription(self):
            if active_subscriptions.get(self.name) is not self:return
            with LIVE_LOCK:
                LIVE_SUBSCRIPTIONS[self.name]['status']='UNSUBSCRIBED'
                _live_invalidate_channel(self.name,'UNSUBSCRIBED')
    try:
        c=LightstreamerClient('https://push.lightstreamer.com','ISSLIVE'); c.addListener(CL())
        transport=os.environ.get('RSO_LIVE_TRANSPORT','AUTO').upper()
        if transport not in ('AUTO','WS-STREAMING','HTTP-STREAMING','HTTP-POLLING','WS-POLLING'):raise ValueError('Unknown RSO_LIVE_TRANSPORT')
        if transport!='AUTO':c.connectionOptions.setForcedTransport(transport)
        LIVE_DIAGNOSTICS['transport']={'status':'CONFIGURED','preference':transport}
        # Isolate each PUI: one rejected identifier cannot block the others.
        def subscribe(key,fields):
            with LIVE_LOCK:
                prev=LIVE_SUBSCRIPTIONS.get(key,{})
                LIVE_SUBSCRIPTIONS[key]={'status':'REQUESTED','received':prev.get('received',0),'schema':fields,'attempts':prev.get('attempts',[])+[{'schema':fields,'prior_code':prev.get('code'),'prior_error':prev.get('error')}], 'callback_errors':prev.get('callback_errors',0)}
            listener=SL(key,fields);active_subscriptions[key]=listener;sub=Subscription('MERGE',[key],fields);listener.sub=sub;sub.setRequestedSnapshot('yes');sub.setRequestedMaxFrequency('1');sub.addListener(listener);c.subscribe(sub)
        for key in LIVE_PUIS:
            try:subscribe(key,['TimeStamp','Value','Status.Class','Status.Indicator','CalibratedData'])
            except Exception as e:
                with LIVE_LOCK:LIVE_SUBSCRIPTIONS[key].update(status='ERROR',error=str(e)[:240])
        live_set_link('CONNECTING');LIVE_CLIENT=c;c.connect()
    except Exception as e:
        live_set_link('ERROR',error=e)


def live_acquisition():
    # Existing rate-controlled and validated source pipeline; single worker.
    from fetch_assets import download_batch
    while not LIVE_STOP.is_set():
        for keys in (['stations'],['nasa_oem'],['soniks'],['kp','protons','weather'],['launches','launches_previous','launches_flight']):
            if LIVE_STOP.is_set():return
            try:
                with GP_UPDATE_LOCK:result=download_batch(keys)
                with LIVE_LOCK:
                    for row in result['outcomes']:LIVE_ACQUISITION[row['source']]=row
            except Exception as e:
                with LIVE_LOCK:
                    for key in keys:LIVE_ACQUISITION[key]={'status':'UNAVAILABLE','detail':str(e)[:240]}
            if keys[0] in ('stations','nasa_oem'):
                try:
                    item=core.source_inventory()['sources'][keys[0]]
                    with LIVE_LOCK:LIVE_ACQUISITION[keys[0]+'_cache']={'status':item['status'],'detail':f"{item['path']} · retrieved {item['retrieved_utc']} · age {item['age_s']} s"}
                except Exception as e:
                    with LIVE_LOCK:LIVE_ACQUISITION[keys[0]+'_cache']={'status':'UNAVAILABLE','detail':str(e)[:240]}
        LIVE_STOP.wait(600)

class Handler(SimpleHTTPRequestHandler):
    extensions_map={**SimpleHTTPRequestHandler.extensions_map,".webp":"image/webp",".jpg":"image/jpeg",".glb":"model/gltf-binary"}
    def __init__(self,*args,**kwargs):super().__init__(*args,directory=str(ROOT/'web'),**kwargs)
    def end_headers(self):
        if urlparse(self.path).path in ("/","/index.html","/app.js","/style.css","/assets/iss.json","/assets/iss_interior_r53.glb"):
            self.send_header("Cache-Control","no-store, max-age=0")
        super().end_headers()
    def do_POST(self):
        path=urlparse(self.path).path
        if path not in ('/api/orbits/update','/api/science/soniks/update','/api/science/weather/update','/api/science/nasa/update','/api/science/cdm','/api/science/atlas','/api/live/research','/api/science/workspace','/api/science/workshop','/api/traffic/load','/api/traffic/import','/api/traffic/scan','/api/traffic/pc-linear'):return self.send_error(404)
        origin=self.headers.get('Origin');host=self.headers.get('Host','')
        if not host.startswith('127.0.0.1:') or origin!='http://'+host:return self.send_error(403)
        try:
            if path.startswith('/api/traffic/'):
                n=int(self.headers.get('Content-Length','0'));limit=160*1024*1024 if path.endswith('/import') else 16*1024*1024 if path.endswith('/scan') else 65536
                if not 0<n<=limit:raise ValueError('Размер запроса каталога/расчёта')
                req=json.loads(self.rfile.read(n))
                if path.endswith('/scan'):data=traffic_job(req)
                elif path.endswith('/pc-linear'):data=core.traffic_pc_linear(req)
                elif path.endswith('/import'):
                    with GP_UPDATE_LOCK:data=core.traffic_import(req['rows'])
                else:
                    key=req['source'];allowed={'stations',*core.TRAFFIC_GROUPS,'kp','protons','neo','weather','soniks','nasa_oem','launches','launches_previous','launches_flight','satcat'}
                    if key not in allowed|{'catalog','environment','launch_registry'}:raise ValueError('Неизвестный источник')
                    keys=['stations',*core.TRAFFIC_GROUPS,'satcat'] if key=='catalog' else ['kp','protons','neo'] if key=='environment' else ['launches','launches_previous','launches_flight'] if key=='launch_registry' else [key]
                    from fetch_assets import download_batch
                    with GP_UPDATE_LOCK:data=download_batch(keys)
                code=200
            elif path=='/api/science/workshop':
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<=4096:raise ValueError('Размер команды мастерской')
                data=spatial_session(json.loads(self.rfile.read(n)));code=200
            elif path=='/api/science/workspace':
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<=16384:raise ValueError('Размер запроса рабочего опыта')
                req=json.loads(self.rfile.read(n));data=resource_session(req) if isinstance(req,dict) and str(req.get('op','')).startswith('session_') else core.workspace_run(req);code=200
            elif path=='/api/live/research':
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<=32 or json.loads(self.rfile.read(n))!={}:raise ValueError('Expected empty observation research request')
                data=live_atlas_research();code=200
            elif path=='/api/science/atlas':
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<=16384:raise ValueError('Atlas request size')
                req=json.loads(self.rfile.read(n))
                if not {'task','t','mode'}<=set(req) or set(req)-{'task','t','mode','allocation'} or req['task'] not in ('circular_regression','relative_research','deep_research','twin_research','coupled_research','diagnosis_research','engineering_research') or req['mode']!='study':raise ValueError('Atlas: только явно выбранная учебная задача')
                data=core.atlas_execute(float(req['t']),req['task'],req.get('allocation'));code=200
            elif path=='/api/science/cdm':
                n=int(self.headers.get('Content-Length','0'))
                if not 0<n<=524288:raise ValueError('CDM request size')
                req=json.loads(self.rfile.read(n));data=core.cdm_probability(req['text'],float(req['hbr']));code=200
            else:
                with GP_UPDATE_LOCK:
                    import time
                    global GP_LAST_ATTEMPT
                    if time.monotonic()-GP_LAST_ATTEMPT.get(path,-1e9)<120:raise ValueError('Повторная попытка доступна через 120 с; соблюдайте период источника')
                    GP_LAST_ATTEMPT[path]=time.monotonic()
                    from fetch_assets import download
                    download({'/api/orbits/update':'stations','/api/science/soniks/update':'soniks','/api/science/weather/update':'weather','/api/science/nasa/update':'nasa_oem'}[path])
                data={'ok':True};code=200
        except Exception as e:data={'error':str(e)};code=422
        raw=json.dumps(data,ensure_ascii=False).encode();self.send_response(code);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
    def do_GET(self):
        u=urlparse(self.path);q=parse_qs(u.query)
        if not u.path.startswith('/api/'):return super().do_GET()
        try:
            if u.path=='/api/live/iss':data=live_snapshot()
            elif u.path=='/api/live/comparison':data=live_orbit_comparison()
            elif u.path=='/api/live/vector':data=live_vector_comparison()
            elif u.path=='/api/live/frame':data=live_frame(float(q.get('t',[time.time()])[0]))
            elif u.path=='/api/live/qualification':data=live_channel_audit()
            elif u.path=='/api/live/geometry':data=live_geometry_registration()
            elif u.path=='/api/live/history':data=live_history(q.get('id',[''])[0],float(q.get('start',[time.time()-3600])[0]),float(q.get('stop',[time.time()])[0]),int(q.get('limit',[500])[0]))
            elif u.path=='/api/state':
                t=float(q.get('t',[core.EPOCH])[0]);
                if not math.isfinite(t):raise ValueError('Некорректная эпоха')
                tlefile=ROOT/'data'/'iss.tle';tle=None
                mode=q.get('mode',['study'])[0]
                if mode not in ('study','tle','catalog'):raise ValueError('Неизвестный источник орбиты')
                if mode=='tle':
                    if not tlefile.exists():raise ValueError('TLE не установлен; режим моделирования доступен отдельно')
                    rows=[x.strip() for x in tlefile.read_text().splitlines() if x.strip()];tle=rows[-2:]
                    tle=valid_tle(tle)
                    try:core.gp_propagate(core.satrec(tuple(tle)),t)
                    except ImportError as e:raise ValueError('Установите SGP4: python3 -m pip install sgp4==2.25') from e
                if mode=='catalog':
                    if not STATE_LOCK.acquire(blocking=False):raise StateBusy('Снимок каталога уже рассчитывается; повтор после завершения')
                    try:
                        data=core.traffic_state(t,q.get('ephemeris',['approx'])[0],selected=int(q.get('selected',[25544])[0]))
                        state_raw=json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()
                    finally:STATE_LOCK.release()
                else:data=core.state(t,tle,q.get('ephemeris',['approx'])[0])
            elif u.path=='/api/map/environment':data=core.map_environment(float(q.get('t',[core.EPOCH])[0]),q.get('ephemeris',['approx'])[0])
            elif u.path=='/api/traffic/scan':
                with TRAFFIC_LOCK:
                    job=q.get('job',[''])[0]
                    if job not in TRAFFIC_JOBS:raise ValueError('Неизвестный/устаревший расчёт')
                    data=dict(TRAFFIC_JOBS[job])
            elif u.path=='/api/sources':data=core.source_inventory(float(q.get('t',[time.time()])[0]))
            elif u.path=='/api/traffic/launches':data=core.traffic_launches()
            elif u.path=='/api/traffic/environment':data=core.traffic_environment()
            elif u.path=='/api/orbits/screen':
                cat,digest,f,_=core.traffic_snapshot()
                if q.get('sha',[digest])[0]!=digest:raise ValueError('Каталог обновился. Получите новый снимок.')
                data=core.screen_pair(float(q['t'][0]),int(q['id'][0]),float(q.get('horizon',[5400])[0]),catalog=cat);data['sha256']=digest
            elif u.path=='/api/orbits/compare':
                cat,digest,f,_=core.traffic_snapshot()
                if q.get('sha',[digest])[0]!=digest:raise ValueError('Каталог обновился. Получите новый снимок.')
                old=core.gp_previous_file(f)
                if old is None:raise ValueError('Нужны два набора GP: загрузите обновление.')
                raw=old.read_bytes();oldcat=core._gp_cached(raw,'json' if old.suffix=='.json' else 'tle');data=core.compare_gp(float(q['t'][0]),int(q['id'][0]),oldcat,cat);data['old_sha256']=hashlib.sha256(raw).hexdigest();data['sha256']=digest
            elif u.path=='/api/science/workshop':
                if q.get('mode',[''])[0]!='study':raise ValueError('Мастерская только в учебном режиме')
                data=workshop_preview(q.get('case',[''])[0],json.loads(q.get('actions',['[]'])[0]))
            elif u.path=='/api/science/coupled':
                if q.get('mode',[''])[0]!='study':raise ValueError('Связанный опыт только в учебном режиме')
                data=core.coupled_preview(float(q['t'][0]),float(q['angle'][0]),float(q['fan'][0]),float(q['duration'][0]),torque=float(q['torque'][0]) if 'torque' in q else None,control=json.loads(q['control'][0]) if 'control' in q else None)
            elif u.path=='/api/science/readiness':
                data=core.science_readiness(float(q.get('t',[core.EPOCH])[0]))
            elif u.path=='/api/science/nasa':
                cat,digest,_,_=core.traffic_snapshot()
                if q.get('sha',[None])[0]!=digest:raise ValueError('Каталог обновился')
                data=core.nasa_oem_compare(float(q['t'][0]),cat,(ROOT/'data/iss_nasa.oem').read_bytes());data['gp_sha256']=digest
            elif u.path=='/api/science/soniks':
                data=core.soniks_compare(float(q['t'][0]) if 't' in q else None)
            elif u.path in ('/api/science/density','/api/science/coordinates'):
                t=float(q['t'][0]);cat,digest,_,_=core.traffic_snapshot()
                if q.get('sha',[None])[0]!=digest:raise ValueError('Каталог обновился')
                n=int(q['id'][0]);name,sat=cat[n];o=core.gp_object(n,name,sat,t,False)
                if u.path.endswith('/coordinates'):data=core.gp_coordinate_check(t,n,cat)
                else:
                    raw=(ROOT/'data/space_weather.csv').read_bytes();data=core.msis_density(t,o['lon'],o['lat'],o['alt'],raw);data['provenance']=core.source_provenance('weather',raw,core.WEATHER_URL)
                data['id']=n;data['gp_sha256']=digest
            elif u.path=='/api/orbits/drag':
                if q.get('atmosphere',['exponential'])[0] not in ('exponential','msis'):raise ValueError('Unknown atmosphere model')
                if q.get('mode',['study'])[0]!='study':raise ValueError('Атмосферный опыт только в учебном режиме')
                data=core.drag_preview(float(q['t'][0]),float(q['perigee'][0]),float(q.get('ballistic',[100])[0]),float(q.get('rho120',[2e-8])[0]),float(q.get('scale',[30])[0]),weather_raw=(ROOT/'data/space_weather.csv').read_bytes() if q.get('atmosphere',['exponential'])[0]=='msis' else None)
            elif u.path=='/api/descent':
                if q.get('mode',['study'])[0]!='study':raise ValueError('Сход доступен только на учебной орбите')
                data=core.descent_preview(float(q.get('t',[core.EPOCH])[0]),float(q.get('perigee',[80])[0]))
            elif u.path=='/api/transfer':data=core.transfer(q.get('target',['moon'])[0],float(q.get('parking',[410])[0]),float(q.get('isp',[320])[0]),float(q.get('mass',[20000])[0]))
            elif u.path=='/api/mission':data=core.mission_preview(q.get('target',['mars'])[0],float(q.get('t',[core.EPOCH])[0]),float(q.get('days',[260])[0]),q.get('ephemeris',['approx'])[0])
            elif u.path=='/api/layers':
                mf=ROOT/'data'/'download_manifest.json';items=json.loads(mf.read_text()) if mf.exists() else {};data={}
                for name in ('night','cloud','milkyway'):
                    f=ROOT/'web'/'assets'/f'{name}.jpg';m=items.get(name,{})
                    if f.exists() and m.get('sha256')==hashlib.sha256(f.read_bytes()).hexdigest():data[name]={'url':f'./assets/{name}.jpg','source':m['source'],'sha256':m['sha256']}
                f=ROOT/'web/assets/stars.json';rawf=ROOT/'data/hyg_v41.csv';m=items.get('stars',{});der=m.get('derived',{})
                if f.is_file() and rawf.is_file() and der.get('sha256')==hashlib.sha256(f.read_bytes()).hexdigest() and m.get('sha256')==hashlib.sha256(rawf.read_bytes()).hexdigest():
                    data['stars']={'url':'./assets/stars.json','source':m['source'],'sha256':der['sha256'],'count':der['count'],'license':'CC BY-SA 4.0'}
            elif u.path=='/api/catalog':data=core.BODIES
            elif u.path=='/api/version':data={'product':'RSO MONITOR','version':core.VERSION,'release':core.RELEASE,'status':'ORBITAL TRAFFIC REVIEW'}
            else:return self.send_error(404)
            code=200
        except StateBusy as e:code=429;data={'error':str(e)}
        except Exception as e:code=422;data={'error':str(e) or 'Некорректный запрос'}
        raw=state_raw if code==200 and u.path=='/api/state' and mode=='catalog' else json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()
        enc={}
        for item in self.headers.get('Accept-Encoding','').split(','):
            parts=item.strip().lower().split(';');quality=1.
            for param in parts[1:]:
                k,_,v=param.strip().partition('=')
                if k=='q':
                    try:quality=float(v)
                    except ValueError:quality=0.
            enc[parts[0]]=quality if 0<=quality<=1 else 0.
        compressed=len(raw)>16384 and enc.get('gzip',enc.get('*',0.))>0
        if compressed:raw=gzip.compress(raw,compresslevel=1)
        self.send_response(code);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Cache-Control','no-store');self.send_header('Vary','Accept-Encoding')
        if compressed:self.send_header('Content-Encoding','gzip')
        self.send_header('Content-Length',str(len(raw)));self.end_headers()
        try:self.wfile.write(raw)
        except (BrokenPipeError,ConnectionResetError):pass
if __name__=='__main__':
    port=int(sys.argv[1]) if len(sys.argv)>1 else 8787
    try: http=ThreadingHTTPServer(('127.0.0.1',port),Handler)
    except OSError as e:
        print(f'Не удалось запустить RSO MONITOR {core.VERSION} / {core.RELEASE} на порту {port}: {e}. Остановите действующий сервер или укажите другой порт. Браузер не будет открыт.',file=sys.stderr,flush=True);sys.exit(1)
    url=f'http://127.0.0.1:{port}'
    print(f'RSO MONITOR {core.VERSION} / {core.RELEASE}: {url}',flush=True)
    if '--open' in sys.argv[2:]:threading.Timer(.25,lambda:webbrowser.open(url)).start()
    if '--live' in sys.argv[2:] and '--offline' not in sys.argv[2:]:
        live_restore_last();live_archive_start()
        threading.Thread(target=live_start,daemon=True,name='iss-public-receiver').start()
        threading.Thread(target=live_acquisition,daemon=True,name='iss-public-sources').start()
    else:LIVE_LINK['status']='OFFLINE'
    try:http.serve_forever()
    except KeyboardInterrupt:pass
    finally:
        if LIVE_CLIENT is not None:LIVE_CLIENT.disconnect()
        if '--live' in sys.argv[2:] and '--offline' not in sys.argv[2:]:live_set_link('STOPPED')
        LIVE_STOP.set()
        if LIVE_ARCHIVE_THREAD:LIVE_ARCHIVE_THREAD.join(timeout=8)
        http.server_close()
