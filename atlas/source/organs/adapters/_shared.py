"""Compatibility exports; all shared implementations are owned by foundation."""
from source.organs.foundation.catalog import (
    load_catalog, lookup, select, passport_rows, materialize, integrity,
    search_law_catalogs, normalize_published_profile, evaluate_published_profile,
)
from source.organs.foundation.schema import legacy_canonical_json, legacy_payload_digest
from source.organs.foundation.theory_compiler import radial_coulomb_potential
