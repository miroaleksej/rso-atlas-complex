#!/bin/bash
set -e
cd "$(dirname "$0")"
PYTHON_BIN="${RSO_PYTHON:-python3}"
if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then echo 'Требуется Python 3.9+ (научный режим 3.11+)'; exit 1; fi
# Optional full source interior import, explicitly requested by operator. No network on normal launch.
if [ "${1:-}" = "--setup-interior" ]; then
  if [ ! -x .venv/bin/python ]; then "$PYTHON_BIN" -m venv .venv; fi
  R53_PIP=(); if [ -n "${RSO_WHEELHOUSE:-}" ]; then R53_PIP=(--no-index --find-links "$RSO_WHEELHOUSE"); fi
  exec .venv/bin/python -m pip install "${R53_PIP[@]}" 'DracoPy==1.7.0' numpy Pillow
fi
if [ "${1:-}" = "--prepare-interior" ] || [ "${1:-}" = "--decode-interior" ]; then
  if [ -x .venv/bin/python ]; then PYTHON_BIN=.venv/bin/python; fi
  exec "$PYTHON_BIN" prepare_geometry.py "$@"
fi
# Use the supplied official source archive for explicit setup, with integrity check.
SGP4_INSTALL='sgp4==2.25'
if { [ "${1:-}" = "--setup-gp" ] || [ "${1:-}" = "--setup-science" ] || [ "${1:-}" = "--setup-live" ]; } && [ -f sources/sgp4-2.25.tar.gz ]; then
  "$PYTHON_BIN" -c 'import hashlib,sys; p="sources/sgp4-2.25.tar.gz"; sys.exit(0 if hashlib.sha256(open(p,"rb").read()).hexdigest()=="e19edc6dcc25d69fb8fde0a267b8f0c44d7e915c7bcbeacf5d3a8b595baf0674" else 1)' || { echo 'Ошибка контрольной суммы локального пакета SGP4 2.25'; exit 1; }
  if [ -z "${RSO_WHEELHOUSE:-}" ]; then SGP4_INSTALL="$PWD/sources/sgp4-2.25.tar.gz"; fi
fi
PIP_ARGS=()
if [ -n "${RSO_WHEELHOUSE:-}" ]; then PIP_ARGS=(--no-index --find-links "$RSO_WHEELHOUSE" --find-links "$PWD/sources"); fi
# Explicit setup only. Do not silently install/download on normal launch.
if [ "${1:-}" = "--setup-live" ]; then
  if [ ! -x .venv/bin/python ]; then "$PYTHON_BIN" -m venv .venv; fi
  exec .venv/bin/python -m pip install "${PIP_ARGS[@]}" "$SGP4_INSTALL" 'lightstreamer-client-lib==2.2.1'
fi
if [ "${1:-}" = "--setup-gp" ]; then
  "$PYTHON_BIN" -m venv .venv
  .venv/bin/python -m pip install "${PIP_ARGS[@]}" "$SGP4_INSTALL"
fi
if [ "${1:-}" = "--setup-science" ]; then
  "$PYTHON_BIN" -c 'import sys; sys.exit(0 if sys.version_info >= (3,11) else 1)' || { echo 'Для научного режима установите Python 3.11+ и задайте RSO_PYTHON=python3.12 (или путь).'; exit 1; }
  if [ -x .venv/bin/python ]; then
    .venv/bin/python -c 'import sys; sys.exit(0 if sys.version_info >= (3,11) else 1)' || { echo 'Существующее .venv использует старый Python. Переименуйте .venv перед установкой научного режима.'; exit 1; }
  fi
  "$PYTHON_BIN" -m venv .venv
  .venv/bin/python -m pip install "${PIP_ARGS[@]}" "$SGP4_INSTALL" 'numpy==2.4.2' 'scipy==1.17.0' 'sympy==1.14.0' 'PyYAML>=6.0' 'cryptography>=42.0' 'pypdf>=5.9.0' 'astropy>=6,<9' 'pymsis==0.12.0' 'spiceypy>=6,<9' Pillow playwright
fi
if [ "${1:-}" = "--atlas-engineering" ] || [ "${1:-}" = "--atlas-engineering-commit" ]; then
  if [ -x .venv/bin/python ]; then PYTHON_BIN=.venv/bin/python; fi
  MODE="$1"; shift
  exec "$PYTHON_BIN" -c 'import core,json,sys; a=json.loads(sys.argv[2]) if len(sys.argv)>2 else None; print(json.dumps(core.atlas_execute(core.EPOCH,"engineering_research",a,commit=sys.argv[1]=="--atlas-engineering-commit"),ensure_ascii=False,indent=2))' "$MODE" "$@"
fi
if [ "${1:-}" = "--atlas-diagnosis" ] || [ "${1:-}" = "--atlas-diagnosis-commit" ]; then
  if [ -x .venv/bin/python ]; then PYTHON_BIN=.venv/bin/python; fi
  MODE="$1"; shift
  exec "$PYTHON_BIN" -c 'import core,json,sys; a=json.loads(sys.argv[2]) if len(sys.argv)>2 else None; t=float(sys.argv[3]) if len(sys.argv)>3 else core.EPOCH+2400; print(json.dumps(core.atlas_execute(t,"diagnosis_research",a,commit=sys.argv[1]=="--atlas-diagnosis-commit"),ensure_ascii=False,indent=2))' "$MODE" "$@"
fi
if [ "${1:-}" = "--atlas-coupled" ] || [ "${1:-}" = "--atlas-coupled-commit" ]; then
  if [ -x .venv/bin/python ]; then PYTHON_BIN=.venv/bin/python; fi
  MODE="$1"; shift
  exec "$PYTHON_BIN" -c 'import core,json,sys; a=json.loads(sys.argv[2]) if len(sys.argv)>2 else None; t=float(sys.argv[3]) if len(sys.argv)>3 else core.EPOCH+2400; print(json.dumps(core.atlas_execute(t,"coupled_research",a,commit=sys.argv[1]=="--atlas-coupled-commit"),ensure_ascii=False,indent=2))' "$MODE" "$@"
fi
if [ "${1:-}" = "--atlas-twin" ] || [ "${1:-}" = "--atlas-twin-commit" ]; then
  if [ -x .venv/bin/python ]; then PYTHON_BIN=.venv/bin/python; fi
  MODE="$1"; shift
  exec "$PYTHON_BIN" -c 'import core,json,sys; a=json.loads(sys.argv[2]) if len(sys.argv)>2 else None; print(json.dumps(core.atlas_execute(core.EPOCH,"twin_research",a,commit=sys.argv[1]=="--atlas-twin-commit"),ensure_ascii=False,indent=2))' "$MODE" "$@"
fi
if [ "${1:-}" = "--atlas-deep" ]; then
  if [ -x .venv/bin/python ]; then PYTHON_BIN=.venv/bin/python; fi
  shift
  exec "$PYTHON_BIN" -c 'import core,json,sys; from pathlib import Path; a=json.loads(sys.argv[1]) if len(sys.argv)>1 else None; p=json.loads(Path(sys.argv[2]).read_text()) if len(sys.argv)>2 else None; print(json.dumps(core.atlas_execute(core.EPOCH,"deep_research",a,p),ensure_ascii=False,indent=2))' "$@"
fi
if [ "${1:-}" = "--atlas-relative" ]; then
  if [ -x .venv/bin/python ]; then PYTHON_BIN=.venv/bin/python; fi
  exec "$PYTHON_BIN" -c 'import core,json; print(json.dumps(core.atlas_execute(core.EPOCH,"relative_research"),ensure_ascii=False,indent=2))'
fi
if [ "${1:-}" = "--atlas-check" ]; then
  if [ -x .venv/bin/python ]; then PYTHON_BIN=.venv/bin/python; fi
  exec "$PYTHON_BIN" -c 'import core,json; print(json.dumps(core.atlas_execute(core.EPOCH),ensure_ascii=False,indent=2))'
fi
# Frozen scientific campaign, same R85 core; no implicit network or installation.
case "${1:-}" in
  --scientific-*)
    if [ -x .venv/bin/python ]; then PYTHON_BIN=.venv/bin/python; fi
    exec "$PYTHON_BIN" audit.py "$@" ;;
esac
# R69: prepare the public telemetry SDK at normal online launch; never require it for offline use.
if { [ "$#" -eq 0 ] || [ "${1:-}" = "--live-probe" ]; } && [ "${RSO_NO_AUTO_SETUP:-0}" != 1 ]; then
  SDK_PY="$PYTHON_BIN"; if [ -x .venv/bin/python ]; then SDK_PY=.venv/bin/python; fi
  if ! "$SDK_PY" -c 'from lightstreamer.client import LightstreamerClient' >/dev/null 2>&1; then
    echo 'R85: подготовка NASA ISSLIVE SDK…'
    if { [ -x .venv/bin/python ] || "$PYTHON_BIN" -m venv --system-site-packages .venv; } && .venv/bin/python -m pip install --disable-pip-version-check --timeout 8 --retries 1 "${PIP_ARGS[@]}" 'lightstreamer-client-lib==2.2.1'; then
      echo 'R85: SDK установлен.'
    else
      echo 'R85: SDK не установлен; ЦУП запустится с явной диагностикой. Проверьте сеть / Python.' >&2
    fi
  fi
fi
if [ -x .venv/bin/python ]; then PYTHON_BIN=.venv/bin/python; fi
# All entry points below use the same selected SGP4 backend, including diagnostics.
RSO_RUN=(server.py 8787 --open --live)
if [ "${1:-}" = "--offline" ]; then RSO_RUN+=(--offline); fi
if [ "${1:-}" = "--doctor" ]; then
  RSO_RUN=(-c 'import core,json,time; t=time.time(); z=core.science_readiness(t); z.update({"version":core.VERSION,"release":core.RELEASE,"inventory":core.source_inventory(t)}); print(json.dumps(z,ensure_ascii=False,indent=2))')
elif [ "${1:-}" = "--refresh-sky" ]; then
  RSO_RUN=(fetch_assets.py stars milkyway)
elif [ "${1:-}" = "--refresh-data" ]; then
  RSO_RUN=(fetch_assets.py catalog launch_registry)
elif [ "${1:-}" = "--refresh-ephemerides" ]; then
  RSO_RUN=(fetch_assets.py lsk pck spk)
elif [ "${1:-}" = "--refresh-reference" ]; then
  RSO_RUN=(fetch_assets.py nasa_oem soniks weather kp protons neo)
elif [ "${1:-}" = "--qualification" ]; then
  RSO_RUN=(audit.py --r50-qualification)
elif [ "${1:-}" = "--live-probe" ]; then
  RSO_RUN=(audit.py --live-upstream-probe "${2:-60}")
elif [ "${1:-}" = "--spatial-water-qualification" ]; then
  RSO_RUN=(audit.py --spatial-water-qualification)
elif [ "${1:-}" = "--hydraulic-transient-qualification" ]; then
  RSO_RUN=(audit.py --hydraulic-transient-qualification)
elif [ "${1:-}" = "--material-transport-qualification" ]; then
  RSO_RUN=(audit.py --material-transport-qualification)
elif [ "${1:-}" = "--gas-fixture-qualification" ]; then
  RSO_RUN=(audit.py --gas-fixture-qualification)
elif [ "${1:-}" = "--docking-sequence-qualification" ]; then
  RSO_RUN=(audit.py --docking-sequence-qualification)
elif [ "${1:-}" = "--ship-propulsion-qualification" ]; then
  RSO_RUN=(audit.py --ship-propulsion-qualification)
elif [ "${1:-}" = "--continuous-contact-qualification" ]; then
  RSO_RUN=(audit.py --continuous-contact-qualification)
elif [ "${1:-}" = "--ship-coupling-qualification" ]; then
  RSO_RUN=(audit.py --r73-ship-coupling)
elif [ "${1:-}" = "--coupling-qualification" ]; then
  RSO_RUN=(audit.py --r72-coupling)
elif [ "${1:-}" = "--architecture-qualification" ]; then
  RSO_RUN=(audit.py --r71-architecture)
elif [ "${1:-}" = "--live-qualification" ]; then
  RSO_RUN=(audit.py --r69-live-qualification)
elif [ "${1:-}" = "--live-qualification-r67" ]; then
  RSO_RUN=(audit.py --r67-live-qualification)
elif [ "${1:-}" = "--live-qualification-r66" ]; then
  RSO_RUN=(audit.py --r66-live-qualification)
elif [ "${1:-}" = "--reliability-qualification" ]; then
  RSO_RUN=(audit.py --r65-qualification)
elif [ "${1:-}" = "--network-qualification" ]; then
  RSO_RUN=(audit.py --r61-qualification)
elif [ "${1:-}" = "--distributed-qualification" ]; then
  RSO_RUN=(audit.py --r60-qualification)
elif [ "${1:-}" = "--thermal-qualification" ]; then
  RSO_RUN=(audit.py --r59-qualification)
elif [ "${1:-}" = "--geometry-qualification" ]; then
  RSO_RUN=(audit.py --geometry-qualification)
elif [ "${1:-}" = "--hybrid-qualification" ]; then
  RSO_RUN=(audit.py --r50-hybrid-only)
elif [ "${1:-}" = "--contact-qualification" ]; then
  RSO_RUN=(audit.py --r49-contact-only)
elif [ "${1:-}" = "--sgp4-cpp-bridge-study" ]; then
  shift
  RSO_RUN=(audit.py --sgp4-cpp-bridge-study "$@")
elif [ "${1:-}" = "--screen-qualification" ]; then
  shift
  RSO_RUN=(audit.py --screen-load "$@")
elif [ "${1:-}" = "--catalog-qualification" ]; then
  shift
  RSO_RUN=(audit.py --catalog-qualification "$@")
elif [ "${1:-}" = "--audit" ]; then
  shift
  RSO_RUN=(audit.py --browser --headed "$@")
elif [ "${1:-}" = "--audit-visual" ]; then
  shift
  RSO_RUN=(audit.py --browser-only --headed "$@")
elif [ "${1:-}" = "--audit-headless" ]; then
  shift
  RSO_RUN=(audit.py --browser "$@")
fi
# Use an installed exact version if present. Otherwise load the shipped official
# pure-Python implementation for this server session; no implicit pip/network install.
if "$PYTHON_BIN" -B -c 'import sgp4,sgp4.api,sys; sys.exit(0 if sgp4.__version__=="2.25" else 1)' >/dev/null 2>&1; then
  exec "$PYTHON_BIN" "${RSO_RUN[@]}"
fi
if [ -f sources/sgp4-2.25.tar.gz ]; then
  RSO_GP_TMP=$(mktemp -d "${TMPDIR:-/tmp}/rso-sgp4.XXXXXXXX")
  trap 'rm -rf -- "$RSO_GP_TMP"' EXIT
  if "$PYTHON_BIN" -B - "$RSO_GP_TMP" <<'PY_SGP4'
import hashlib,sys,tarfile
from pathlib import Path
p=Path('sources/sgp4-2.25.tar.gz'); dst=Path(sys.argv[1])/'sgp4'
if hashlib.sha256(p.read_bytes()).hexdigest()!='e19edc6dcc25d69fb8fde0a267b8f0c44d7e915c7bcbeacf5d3a8b595baf0674': raise ValueError('SGP4 archive SHA-256 mismatch')
dst.mkdir()
with tarfile.open(p,'r:gz') as f:
    for m in f:
        parts=m.name.split('/')
        if len(parts)==3 and parts[:2]==['sgp4-2.25','sgp4'] and m.isfile() and parts[2] not in ('','.','..'):
            (dst/parts[2]).write_bytes(f.extractfile(m).read())
if not ((dst/'api.py').is_file() and (dst/'propagation.py').is_file()): raise ValueError('Incomplete SGP4 archive')
PY_SGP4
  then
    export PYTHONPATH="$RSO_GP_TMP${PYTHONPATH:+:$PYTHONPATH}"
    if "$PYTHON_BIN" -B -c 'import sgp4,sgp4.api,sys; sys.exit(0 if sgp4.__version__=="2.25" else 1)'; then
      echo 'SGP4 2.25: локальный Python-режим из проверенного архива; C++ ускорение — --setup-gp.'
      "$PYTHON_BIN" -B "${RSO_RUN[@]}"
      exit $?
    fi
  fi
  echo 'Локальный SGP4 недоступен. Карта Земли и учебный режим остаются доступными.'
  rm -rf -- "$RSO_GP_TMP"; trap - EXIT
fi
exec "$PYTHON_BIN" "${RSO_RUN[@]}"
