"""Sparse scientific-cell catalog and canonical owner registry."""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Sequence, Tuple

from source.organs.foundation.domains import DOMAIN_REGISTRIES
from source.organs.foundation.schema import CellOccupancy, LawPassport, ProjectionRecord, canonical_json, digest_payload


class LawCatalog:
    def __init__(self) -> None:
        self.passports: Dict[str, LawPassport] = {}
        self.cells: Dict[str, CellOccupancy] = {}
        self.owner_to_cell: Dict[str, str] = {}
        self.projections: Dict[str, ProjectionRecord] = {}
        # Qualified owner→axis bindings are an ontology overlay, not new passports.
        self.owner_axis_bindings: Dict[str, set[str]] = {}

    @staticmethod
    def cell_id(domain_id: str, coordinates: Mapping[str, Any]) -> str:
        registry = DOMAIN_REGISTRIES[domain_id]
        payload = {
            "schema": registry.schema_version,
            "domain": domain_id,
            "coordinates": {k: coordinates[k] for k in sorted(coordinates)},
        }
        return "CELL-" + digest_payload(payload)[:16].upper()

    def add_passport(self, passport: LawPassport) -> None:
        if passport.owner_id in self.passports:
            raise ValueError(f"duplicate canonical owner {passport.owner_id}")
        if passport.domain_id not in DOMAIN_REGISTRIES:
            raise ValueError(f"unknown domain {passport.domain_id}")
        registry = DOMAIN_REGISTRIES[passport.domain_id]
        registry.validate_coordinate(passport.scientific_coordinate)
        expected_cell = self.cell_id(passport.domain_id, passport.scientific_coordinate)
        if passport.home_cell_id != expected_cell:
            raise ValueError(f"{passport.owner_id}: home-cell mismatch {passport.home_cell_id} != {expected_cell}")
        if passport.owner_id in self.owner_to_cell:
            raise ValueError(f"owner already assigned to home-cell: {passport.owner_id}")
        old = self.cells.get(expected_cell)
        occupants = tuple(sorted(set((old.occupant_owner_ids if old else ()) + (passport.owner_id,))))
        self.cells[expected_cell] = CellOccupancy(expected_cell, passport.domain_id, dict(passport.scientific_coordinate), occupants, registry.digest)
        self.passports[passport.owner_id] = passport
        self.owner_to_cell[passport.owner_id] = expected_cell

    def add_owner_axis_binding(self, owner_id: str, axis_fq: str) -> None:
        owner_id = str(owner_id).strip()
        axis_fq = str(axis_fq).strip()
        if owner_id not in self.passports:
            raise ValueError(f"owner-axis binding references unknown owner: {owner_id}")
        if "." not in axis_fq:
            raise ValueError(f"owner-axis binding requires fully-qualified axis: {axis_fq}")
        domain_id, axis_id = axis_fq.split(".", 1)
        passport = self.passports[owner_id]
        if domain_id != passport.domain_id:
            raise ValueError(f"owner-axis binding crosses owner domain without a bridge: {owner_id} -> {axis_fq}")
        registry = DOMAIN_REGISTRIES.get(domain_id)
        if registry is None or axis_id not in registry.axes:
            raise ValueError(f"owner-axis binding references unknown canonical axis: {axis_fq}")
        self.owner_axis_bindings.setdefault(owner_id, set()).add(axis_fq)

    def effective_owner_axis_bindings(self, owner_id: str) -> tuple[str, ...]:
        passport = self.passports[owner_id]
        registry = DOMAIN_REGISTRIES[passport.domain_id]
        direct = {
            f"{passport.domain_id}.{axis_id}"
            for axis_id, value in passport.scientific_coordinate.items()
            if axis_id in registry.axes and value not in (None, "", (), [], {})
        }
        return tuple(sorted(direct | set(self.owner_axis_bindings.get(owner_id, set()))))

    def add_projection(self, projection: ProjectionRecord) -> None:
        if projection.projection_id in self.projections:
            raise ValueError(f"duplicate projection {projection.projection_id}")
        if projection.source_owner_id not in self.passports:
            raise ValueError(f"projection source owner not registered: {projection.source_owner_id}")
        if projection.target_cell_id not in self.cells:
            raise ValueError(f"projection target cell not registered: {projection.target_cell_id}")
        if not projection.transformation.canonical:
            raise ValueError("projection requires an exact transformation expression")
        self.projections[projection.projection_id] = projection

    def search(self, query: str, *, domain_id: str | None = None, limit: int = 20) -> List[LawPassport]:
        tokens = [t.casefold() for t in query.split() if t.strip()]
        ranked: List[Tuple[int, str, LawPassport]] = []
        for passport in self.passports.values():
            if domain_id and passport.domain_id != domain_id:
                continue
            haystack = " ".join((passport.owner_id, passport.name_ru, passport.formula.source, passport.domain_id)).casefold()
            score = sum(3 if token in passport.name_ru.casefold() else 1 for token in tokens if token in haystack)
            if not tokens or score:
                ranked.append((-score, passport.owner_id, passport))
        return [row[2] for row in sorted(ranked)[: max(0, limit)]]

    def find_by_dimensions(self, dimension_vector: Sequence[str]) -> List[LawPassport]:
        target = tuple(str(v) for v in dimension_vector)
        result = []
        for passport in self.passports.values():
            vectors = passport.quantity_semantics.get("dimension_vectors", [])
            if any(tuple(str(v) for v in vector) == target for vector in vectors if isinstance(vector, (list, tuple))):
                result.append(passport)
        return sorted(result, key=lambda p: p.owner_id)

    def get_passport(self, owner_id: str) -> LawPassport:
        return self.passports[owner_id]

    def find_home_cell(self, owner_id: str) -> CellOccupancy:
        return self.cells[self.owner_to_cell[owner_id]]

    def digest(self) -> str:
        payload = {
            "passports": {k: asdict(v) for k, v in sorted(self.passports.items())},
            "cells": {k: asdict(v) for k, v in sorted(self.cells.items())},
            "projections": {k: asdict(v) for k, v in sorted(self.projections.items())},
            "owner_axis_bindings": {k: sorted(v) for k, v in sorted(self.owner_axis_bindings.items())},
        }
        return digest_payload(payload)

    @classmethod
    def load_jsonl(cls, paths: Iterable[str | Path]) -> "LawCatalog":
        from source.organs.foundation.runtime import passport_from_persisted
        catalog = cls()
        for path in paths:
            for line in Path(path).read_text(encoding="utf-8").splitlines():
                if line.strip():
                    catalog.add_passport(passport_from_persisted(json.loads(line)))
        return catalog


# Registered intersection views (not proof or discovery).
def load_catalog(root, filename, schema):
    path = Path(root) / 'data' / 'passports' / filename
    db = json.loads(path.read_text(encoding='utf-8'))
    if db.get('schema') != schema:
        raise ValueError(f'unsupported intersection-law database schema: {schema}')
    return path, db

def lookup(rows, key, value):
    matches = [row for row in rows if row.get(key) == value]
    if not matches:
        raise KeyError(value)
    if len(matches) != 1:
        raise ValueError(f'ambiguous {key}: {value!r}')
    return matches[0]

def select(rows, *, limit=None, owner_id_contains=None, domain_id=None,
           source_owner_id=None, classification=None, novelty_status_contains=None,
           audit_field='novelty_audit', min_intersection_order=0,
           closure_family_id=None, family_prefix=None):
    result = []
    for row in rows:
        owners = tuple(row.get('source_owner_ids', ()))
        if owner_id_contains and owner_id_contains not in str(row.get('owner_id', '')):
            continue
        if domain_id and row.get('domain_id') != domain_id:
            continue
        if source_owner_id is not None and source_owner_id not in owners:
            continue
        if classification and row.get('classification') != classification:
            continue
        if novelty_status_contains and novelty_status_contains not in str(row.get(audit_field, {}).get('status', '')):
            continue
        if len(owners) < int(min_intersection_order):
            continue
        if closure_family_id and row.get('closure_family_id') != closure_family_id:
            continue
        if family_prefix is not None and not str(row.get('family_id', '')).startswith(family_prefix):
            continue
        result.append(row)
    return result if limit is None else result[:max(0, int(limit))]

def passport_rows(paths):
    for path in paths:
        for line in path.read_text(encoding='utf-8').splitlines():
            if line.strip():
                yield json.loads(line)

def materialize(db, family_id, parameters=None, *, extended=False, require_usage=False):
    params = dict(parameters or {})
    family = lookup(db.get('closure_families', ()), 'family_id', family_id)
    # JSON identity distinguishes 1, 1.0 and true, unlike Python equality.
    def parameter_key(value):
        return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    key = parameter_key(params)
    matches = [dict(x) for x in family.get('parameter_grid', ({},)) if parameter_key(dict(x)) == key]
    if len(matches) != 1:
        raise ValueError('parameters must identify exactly one declared deterministic materialization')
    params = matches[0]
    owners = tuple(family.get('source_owner_ids', ()))
    usage = dict(family.get('source_usage', {}))
    interfaces = tuple(family.get('interface_variables', ()))
    if not owners or not all(isinstance(x, str) and x.strip() for x in owners) or len(set(owners)) != len(owners):
        raise ValueError('family requires distinct source owners')
    if not str(family.get('validity_intersection') or '').strip():
        raise ValueError('family has no declared validity intersection')
    if require_usage or family_id.startswith('FAM-XD-'):
        if set(usage) != set(owners) or not all(str(v or '').strip() for v in usage.values()):
            raise ValueError('family source_usage does not account for every source owner')
    if family_id.startswith('FAM-XD-'):
        if not interfaces or family.get('cross_domain_validity_gate') != 'PASS_SHARED_PHYSICAL_CARRIER_OR_EXPLICIT_INTERFACE_VARIABLE' or not str(family.get('unit_system') or '').strip():
            raise ValueError('cross-domain interface, validity or unit contract missing')
    formula = family.get('formula_template')
    if not isinstance(formula, str) or not formula.strip():
        raise ValueError('family has no explicit formula template')
    result = dict(family_id=family_id, name_ru=str(family.get('name_template', family.get('name_ru', ''))).format(**params),
                  formula=formula.format(**params), source_owner_ids=owners,
                  source_usage=usage, interface_variables=interfaces, validity_intersection=family.get('validity_intersection'),
                  assumptions=tuple(family.get('assumptions', ())), derivation=tuple(family.get('derivation', ())),
                  classification=family.get('classification'), theorem_strength=family.get('theorem_strength'), family_parameters=params)
    if extended:
        result.update(unit_system=str(family.get('unit_system', 'SOURCE_DECLARED')), constants=tuple(family.get('constants', ())), physical_status=family.get('physical_status'))
    return result

def integrity(db, digest, *, blank_record_digest=False, check_record_digests=True):
    """Schema-level checks only. Preserve historical hash encoding by argument."""
    result = {'database_digest_ok': db.get('database_digest') == digest({k:v for k,v in db.items() if k != 'database_digest'})}
    for collection, key, name in [('source_laws','owner_id','source'), ('laws','law_id','law'), ('closure_families','family_id','family')]:
        rows = db.get(collection, ())
        ids = [r.get(key) for r in rows]
        result[name+'_ids_unique'] = bool(ids) and all(isinstance(i,str) and i.strip() for i in ids) and len(set(ids)) == len(ids)
        if check_record_digests:
            field = {'source':'source_law_digest','law':'law_digest','family':'family_digest'}[name]
            result[name+'_digests_ok'] = all(r.get(field) == digest({**{k:v for k,v in r.items() if k != field}, **({field:''} if blank_record_digest else {})}) for r in rows)
    return result

def search_law_catalogs(catalogs: Mapping[str, Mapping[str, Any]], *, collection="laws", limit=None, **filters):
    """Search all caller-supplied authoritative catalogs with one filter implementation.

    Preserve catalog provenance and distinct records with equal local IDs. This is
    a view of existing records, not a derivation of new cross-domain laws.
    No database is fabricated or modified, and there is no independent state.
    """
    if collection not in ("source_laws", "laws", "closure_families"):
        raise ValueError("unknown law catalog collection")
    result = []
    for catalog_id, database in catalogs.items():
        for row in select(database.get(collection, ()), **filters):
            result.append({"catalog_id": catalog_id, "database_digest": database.get("database_digest"), "record": row})
    return result if limit is None else result[:max(0, int(limit))]


# Published tabulated profiles, approximate between nodes.
def normalize_published_profile(values):
    """Subtract the minimum of a finite, nonempty published profile."""
    import numpy as np
    values = np.asarray(values, dtype=float)
    if not values.size or not np.all(np.isfinite(values)):
        raise ValueError("published profile must be nonempty and finite")
    return values - float(np.min(values))

def evaluate_published_profile(axis, values, value, *, periodic=False):
    """Piecewise-linear evaluation of a published statistical profile only.

    This is an approximation between observed grid nodes; it is never a proof,
    a new physical law, or an event-level likelihood for an arbitrary operator.
    Out-of-domain non-periodic queries retain the existing +inf convention.
    """
    import numpy as np
    x = np.asarray(axis, dtype=float).reshape(-1)
    y = normalize_published_profile(values).reshape(-1)
    if x.shape != y.shape or x.size < 2 or not np.all(np.isfinite(x)) or np.any(np.diff(x) <= 0):
        raise ValueError("published profile grid must be finite, strictly increasing and aligned")
    q = float(value)
    if not np.isfinite(q):
        raise ValueError("profile coordinate must be finite")
    if periodic:
        period = float(x[-1] - x[0])
        if not np.isfinite(period) or period <= 0:
            raise ValueError("periodic profile requires a positive finite period")
        q = ((q - x[0]) % period) + x[0]
    if q < x[0] or q > x[-1]:
        return float("inf")
    return float(np.interp(q, x, y))
