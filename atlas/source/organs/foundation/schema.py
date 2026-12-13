"""Canonical scientific schema for the Φ-Compiler law-space federation.

Typed Python objects in this module are the authoritative representation.
Human-readable LaTeX, JSON and HTML are projections of these objects, not
parallel owners of scientific meaning.
"""
from __future__ import annotations

import dataclasses
import hashlib
import json
import re
from fractions import Fraction

try:
    import numpy as np
except ImportError:  # law-space schema itself remains importable without NumPy
    np = None

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, Iterable, List, Mapping, Sequence, Tuple

LAWSPACE_SCHEMA = "phi-lawspace/v6.1-science-atlas-core"
OWNER_VERSION = "6.1.0"


def _json_default(obj: Any) -> Any:
    if isinstance(obj, Fraction):
        return {"$atlas_exact_fraction": [obj.numerator, obj.denominator]}
    if np is not None and isinstance(obj, np.generic):
        return obj.item()
    if np is not None and isinstance(obj, np.ndarray):
        if np.iscomplexobj(obj):
            return [[{"real": float(v.real), "imag": float(v.imag)} for v in row] for row in obj] if obj.ndim > 1 else [{"real": float(v.real), "imag": float(v.imag)} for v in obj]
        return obj.tolist()
    if isinstance(obj, complex):
        return {"real": float(obj.real), "imag": float(obj.imag)}
    if isinstance(obj, Enum):
        return obj.value
    if dataclasses.is_dataclass(obj):
        return dataclasses.asdict(obj)
    if isinstance(obj, tuple):
        return list(obj)
    raise TypeError(type(obj).__name__)


def canonical_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=_json_default)


def digest_payload(value: Any) -> str:
    return hashlib.sha256(canonical_json(value).encode("utf-8")).hexdigest()


def canonical_json_chunks(value: Any, depth: int = 4):
    """Canonical wire bytes with bounded intermediate container serialization.

    Splitting JSON-native containers does not alter ordering, encodings or
    exact scalar conversion. Non-native leaves use the original encoder.
    """
    if depth > 0 and type(value) is dict and all(type(k) is str for k in value):
        yield b"{"
        for i, key in enumerate(sorted(value)):
            if i:
                yield b"," 
            yield canonical_json(key).encode("utf-8") + b":"
            yield from canonical_json_chunks(value[key], depth - 1)
        yield b"}"
    elif depth > 0 and type(value) in (list, tuple):
        yield b"["
        for i, item in enumerate(value):
            if i:
                yield b"," 
            yield from canonical_json_chunks(item, depth - 1)
        yield b"]"
    else:
        yield canonical_json(value).encode("utf-8")


def stream_digest_payload(value: Any) -> str:
    h = hashlib.sha256()
    for chunk in canonical_json_chunks(value):
        h.update(chunk)
    return h.hexdigest()


# The two scientific owners retain their original logical schemas and digests.
# This is a physical storage adapter, not an additional scientific ledger.
_STATE_MARKER = b'ATLAS-INDEXED-SCIENTIFIC-DOCUMENT/v1\n'
_STATE_NAMES = {'persistent_research_portfolio.json', 'universal_knowledge_state.json'}
_STATE_BLOCK_MAX = 1 << 20
_STATE_BLOCK_MIN = 1 << 16
_STATE_ANCHOR = re.compile(rb'"digest"\s*:\s*"[0-9a-f]{2}0')


def _indexed_location(path):
    from pathlib import Path
    p = Path(path).resolve()
    if p.name not in _STATE_NAMES:
        return p, None, None
    return p, p.parent.parent / 'scientific-memory.sqlite3', p.parent.name + '/' + p.name


def _state_connection(database, *, readonly=False):
    import sqlite3
    if readonly:
        conn = sqlite3.connect(database.as_uri() + '?mode=ro', uri=True, timeout=60)
    else:
        if not database.is_file():
            raise ValueError('indexed scientific memory missing')
        conn = sqlite3.connect(database, timeout=60)
    conn.execute('PRAGMA foreign_keys=ON')
    return conn


def is_indexed_state(path):
    p, database, key = _indexed_location(path)
    if database is None:
        return False
    marker = False
    if p.is_file():
        with p.open('rb') as f:
            marker = f.read(len(_STATE_MARKER)+1) == _STATE_MARKER
    if marker and not database.is_file():
        raise ValueError('indexed scientific memory missing')
    if database.is_file():
        from contextlib import closing
        with closing(_state_connection(database, readonly=True)) as conn:
            registered = conn.execute('SELECT 1 FROM documents WHERE name=?', (key,)).fetchone() is not None
        if registered != marker:
            raise ValueError('conflicting or missing scientific state marker: ' + key)
    return marker


def state_document_exists(path):
    from pathlib import Path
    return is_indexed_state(path) or Path(path).is_file()


def _state_blocks(chunks):
    """Deterministic bounded blocks. Anchors reduce shifts on local edits;
    arbitrary JSON without anchors still has the bounded fixed-size fallback."""
    buf = bytearray()
    for chunk in chunks:
        view = memoryview(chunk)
        while view:
            n = min(len(view), _STATE_BLOCK_MAX - len(buf))
            buf.extend(view[:n]); view = view[n:]
            if len(buf) == _STATE_BLOCK_MAX:
                match = _STATE_ANCHOR.search(buf, _STATE_BLOCK_MIN)
                cut = match.end() if match else len(buf)
                yield bytes(buf[:cut]); del buf[:cut]
    while len(buf) > _STATE_BLOCK_MIN:
        match = _STATE_ANCHOR.search(buf, _STATE_BLOCK_MIN)
        if not match:
            break
        cut = match.end(); yield bytes(buf[:cut]); del buf[:cut]
    if buf:
        yield bytes(buf)


def _unpack_state_block(packed, size, digest):
    import zlib
    if not 0 < size <= _STATE_BLOCK_MAX:
        raise ValueError('invalid scientific block size')
    decoder = zlib.decompressobj()
    try:
        data = decoder.decompress(packed, size+1)
    except zlib.error as exc:
        raise ValueError('damaged scientific block') from exc
    if (len(data) != size or not decoder.eof or decoder.unused_data or decoder.unconsumed_tail
            or hashlib.sha256(data).hexdigest() != digest):
        raise ValueError('scientific block integrity mismatch')
    return data


def _write_state_blocks(conn, key, chunks):
    import zlib
    h = hashlib.sha256(); size = count = inserted = 0
    conn.execute('INSERT OR IGNORE INTO documents VALUES (?,0,?,0)', (key, ''))
    for data in _state_blocks(chunks):
        digest = hashlib.sha256(data).hexdigest()
        h.update(data); size += len(data)
        old = conn.execute('SELECT raw_size, packed FROM blocks WHERE hash=?', (digest,)).fetchone()
        if old is None:
            conn.execute('INSERT INTO blocks VALUES (?,?,?)', (digest,len(data),zlib.compress(data, 3)))
            inserted += 1
        elif _unpack_state_block(old[1], old[0], digest) != data:
            raise ValueError('scientific block content collision')
        conn.execute('INSERT INTO document_blocks VALUES (?,?,?) ON CONFLICT(name,ordinal) DO UPDATE SET hash=excluded.hash WHERE hash!=excluded.hash', (key,count,digest))
        count += 1
    conn.execute('DELETE FROM document_blocks WHERE name=? AND ordinal>=?', (key,count))
    conn.execute('UPDATE documents SET raw_size=?, sha256=?, block_count=? WHERE name=?', (size,h.hexdigest(),count,key))
    return {'size':size,'sha256':h.hexdigest(),'blocks':count,'inserted_blocks':inserted}


def _indexed_state_bytes(conn, key):
    meta = conn.execute('SELECT raw_size,sha256,block_count FROM documents WHERE name=?', (key,)).fetchone()
    if meta is None:
        raise ValueError('indexed scientific document missing')
    from collections import OrderedDict
    # Per coherent SQLite snapshot only. Cache exact packed bytes as well as
    # the verified plaintext; a repeated hash alone must not hide corruption.
    checked=OrderedDict(); cache_bytes=0; cache_limit=16<<20
    h=hashlib.sha256(); size=count=0
    for ordinal,digest,raw_size,packed in conn.execute('SELECT r.ordinal,r.hash,b.raw_size,b.packed FROM document_blocks r LEFT JOIN blocks b ON b.hash=r.hash WHERE r.name=? ORDER BY r.ordinal',(key,)):
        if ordinal != count or packed is None:
            raise ValueError('scientific block sequence incomplete')
        prior=checked.get(digest)
        if prior is not None and prior[0]==raw_size and prior[1]==packed:
            data=prior[2]; checked.move_to_end(digest)
        else:
            data=_unpack_state_block(packed,raw_size,digest)
            if prior is not None:
                raise ValueError('conflicting scientific block under one digest')
            cost=len(data)+len(packed)
            if cost<=cache_limit:
                while checked and cache_bytes+cost>cache_limit:
                    _,old=checked.popitem(last=False); cache_bytes-=len(old[1])+len(old[2])
                checked[digest]=(raw_size,packed,data); cache_bytes+=cost
        h.update(data); size+=len(data); count+=1
        yield data
    if (size,h.hexdigest(),count) != tuple(meta):
        raise ValueError('indexed scientific document digest mismatch')


def open_state_document(path):
    """Open a coherent, verified streaming snapshot using the legacy parser."""
    import io
    from contextlib import contextmanager, closing
    @contextmanager
    def reader():
        if not is_indexed_state(path):
            with open(path,'r',encoding='utf-8') as f:
                yield f
            return
        _,database,key=_indexed_location(path)
        with closing(_state_connection(database,readonly=True)) as conn:
            conn.execute('BEGIN')
            iterator=iter(_indexed_state_bytes(conn,key))
            class Stream(io.RawIOBase):
                def __init__(self):
                    super().__init__(); self.remaining=memoryview(b'')
                def readable(self): return True
                def readinto(self, target):
                    if not self.remaining:
                        try: self.remaining=memoryview(next(iterator))
                        except StopIteration: return 0
                    n=min(len(target),len(self.remaining))
                    target[:n]=self.remaining[:n]; self.remaining=self.remaining[n:]
                    return n
            with io.TextIOWrapper(io.BufferedReader(Stream()), encoding='utf-8') as f:
                yield f
                # Even a partial reader authenticates the complete snapshot.
                while f.read(1 << 20): pass
    return reader()


def publish_indexed_state(path, chunks):
    """Caller holds the existing owner CAS lock; SQLite atomically replaces
    the document's block index. Old logical history remains in the document."""
    from contextlib import closing
    if not is_indexed_state(path):
        raise ValueError('scientific document not migrated')
    _,database,key=_indexed_location(path)
    with closing(_state_connection(database)) as conn, conn:
        conn.execute('BEGIN IMMEDIATE')
        result=_write_state_blocks(conn,key,chunks)
        conn.execute('DELETE FROM blocks WHERE NOT EXISTS (SELECT 1 FROM document_blocks WHERE hash=blocks.hash)')
        return result


def migrate_scientific_documents(paths):
    """Offline migration on a copy: verify original bytes before replacing
    the two logical paths with markers. A partial cutover fails closed."""
    import sqlite3, os
    from pathlib import Path
    from contextlib import closing
    locations=[_indexed_location(p) for p in paths]
    if len(locations)!=2 or {p.name for p,_,_ in locations}!=_STATE_NAMES:
        raise ValueError('both original scientific documents required')
    database=locations[0][1]
    if database is None or any(db!=database for _,db,_ in locations) or database.exists():
        raise ValueError('migration requires one fresh common state root')
    if any(not p.is_file() for p,_,_ in locations):
        raise ValueError('original scientific documents missing')
    temp=database.with_suffix('.migration-tmp')
    if temp.exists(): raise ValueError('unfinished migration exists')
    results={}
    def raw_chunks(p):
        with p.open('rb') as f:
            while (chunk:=f.read(_STATE_BLOCK_MAX)): yield chunk
    try:
        with closing(sqlite3.connect(temp)) as conn, conn:
            conn.executescript('''PRAGMA foreign_keys=ON;
                CREATE TABLE documents(name TEXT PRIMARY KEY, raw_size INTEGER NOT NULL, sha256 TEXT NOT NULL, block_count INTEGER NOT NULL);
                CREATE TABLE blocks(hash TEXT PRIMARY KEY, raw_size INTEGER NOT NULL, packed BLOB NOT NULL);
                CREATE TABLE document_blocks(name TEXT NOT NULL REFERENCES documents(name), ordinal INTEGER NOT NULL, hash TEXT NOT NULL REFERENCES blocks(hash), PRIMARY KEY(name,ordinal));
                CREATE INDEX block_references ON document_blocks(hash);''')
            conn.execute('BEGIN IMMEDIATE')
            for p,_,key in locations:
                results[key]=_write_state_blocks(conn,key,raw_chunks(p))
                # Independently compare all restored bytes to the source hash.
                h=hashlib.sha256()
                for block in raw_chunks(p): h.update(block)
                if h.hexdigest()!=results[key]['sha256']: raise ValueError('source changed during migration')
                for _ in _indexed_state_bytes(conn,key): pass
            if conn.execute('PRAGMA integrity_check').fetchone()!=('ok',):
                raise ValueError('SQLite integrity check failed')
        os.replace(temp,database)
        for p,_,key in locations:
            marker=p.with_suffix('.indexed-tmp')
            with marker.open('xb') as f:
                f.write(_STATE_MARKER); f.flush(); os.fsync(f.fileno())
            os.replace(marker,p)
        for directory in {database.parent,*(p.parent for p,_,_ in locations)}:
            fd=os.open(directory,os.O_RDONLY); os.fsync(fd); os.close(fd)
        return results
    finally:
        temp.unlink(missing_ok=True)


class CanonicalProjectionOrderError(ValueError):
    """A valid but noncanonical-order document requires the full legacy reader."""


def load_json_bounded(path, *, split_depth: int = 3, chunk_chars: int = 1 << 20,
                      projection=None) -> Any:
    """Parse the unchanged JSON format without materializing the whole text.

    At large container boundaries use the standard JSON decoder on individual
    values. Strings, integer precision, floats, duplicate-key behavior and
    decoding errors follow json.JSONDecoder. Depth controls only parsing
    granularity, not the mathematical objects accepted or retained.

    With projection(path, value), return (projected_value, canonical_body_sha256).
    The hash includes every parsed value except the root digest member. It is
    computed before applying the projection callback; callback results must
    never be used as the authenticated full document. At streamed object
    boundaries keys must be strictly increasing, or the caller must use the
    general full decoder. The projection is intended for root JSON objects.
    """
    if chunk_chars < 1 or split_depth < 0 or (projection is not None and split_depth < 1):
        raise ValueError("invalid JSON read allocation")
    # A projection hashes every original parsed value, including discarded
    # branches. It is not a digest of the projection. Only sorted unique keys
    # at streamed boundaries permit direct canonical hashing; otherwise the
    # caller can fall back to the unchanged general full reader.
    hasher = hashlib.sha256() if projection is not None else None
    decoder = json.JSONDecoder()
    whitespace = re.compile(r"[ \t\r\n]*")
    with open_state_document(path) as source:
        buf = ""
        pos = 0
        eof = False
        last_scalar_chars = 0

        def fill(size=chunk_chars):
            nonlocal buf, pos, eof
            if eof:
                return
            more = source.read(size)
            buf = buf[pos:] + more
            pos = 0
            if not more:
                eof = True

        def peek():
            nonlocal pos
            while True:
                pos = whitespace.match(buf, pos).end()
                if pos < len(buf):
                    return buf[pos]
                if eof:
                    return ""
                fill()

        def take(expected):
            nonlocal pos
            if peek() != expected:
                raise json.JSONDecodeError("Expected " + repr(expected), buf, pos)
            pos += 1

        def scalar():
            nonlocal pos, last_scalar_chars
            peek()
            while True:
                try:
                    value, end = decoder.raw_decode(buf, pos)
                except json.JSONDecodeError:
                    if eof:
                        raise
                else:
                    # A number or literal can end provisionally at a read
                    # boundary. Require the next separator or physical EOF.
                    if ((end == len(buf) and eof) or
                        (end < len(buf) and buf[end] in " \t\r\n,:]}") ):
                        last_scalar_chars = end-pos
                        pos = end
                        return value
                    if eof:
                        raise json.JSONDecodeError("Invalid JSON value separator", buf, end)
                fill(max(chunk_chars, len(buf) - pos))

        def emit(data, hashing):
            if hashing and hasher is not None:
                hasher.update(data)

        def value(depth, path=(), hashing=True):
            ch = peek()
            if depth > 0 and ch == "{":
                take("{")
                emit(b"{", hashing)
                result = {}
                previous = None
                emitted = False
                if peek() != "}":
                    while True:
                        if peek() != '"':
                            raise json.JSONDecodeError("Expected object key", buf, pos)
                        key = scalar()
                        if hasher is not None and previous is not None and key <= previous:
                            raise CanonicalProjectionOrderError("unordered or duplicate streamed key")
                        previous = key
                        take(":")
                        child_hashing = hashing and not (hasher is not None and not path and key == "digest")
                        if child_hashing and hasher is not None:
                            if emitted:
                                emit(b",", True)
                            emit(canonical_json(key).encode("utf-8") + b":", True)
                            emitted = True
                        result[key] = value(depth - 1, path + (key,), child_hashing)
                        if peek() == "}":
                            break
                        take(",")
                take("}")
                emit(b"}", hashing)
            elif depth > 0 and ch == "[":
                take("[")
                emit(b"[", hashing)
                result = []
                if peek() != "]":
                    while True:
                        if result:
                            emit(b",", hashing)
                        result.append(value(depth - 1, path + (len(result),), hashing))
                        if peek() == "]":
                            break
                        take(",")
                take("]")
                emit(b"]", hashing)
            else:
                result = scalar()
                if hasher is not None and hashing:
                    # Parsed bounded leaves can use the SAME C-backed JSON
                    # encoder directly. Large leaves retain streaming hashing.
                    if last_scalar_chars <= chunk_chars:
                        emit(canonical_json(result).encode('utf-8'), True)
                    else:
                        for chunk in canonical_json_chunks(result):
                            emit(chunk, True)
            return projection(path, result) if projection is not None else result

        result = value(split_depth)
        if peek():
            raise json.JSONDecodeError("Extra data", buf, pos)
        return (result, hasher.hexdigest()) if hasher is not None else result


def normalize_canonical_wire(value: Any) -> Any:
    """Same JSON wire normalization, sharing already normalized subtrees.

    Callers treat the resulting tree as read-only until serialization. This
    avoids a full encode/decode clone of the historical scientific ledger.
    """
    if type(value) in (str, int, float, bool, type(None)):
        return value
    if type(value) is dict and all(type(k) is str for k in value):
        changed = None
        for key, item in value.items():
            normalized = normalize_canonical_wire(item)
            if normalized is not item:
                if changed is None:
                    changed = dict(value)
                changed[key] = normalized
        return value if changed is None else changed
    if type(value) is list:
        changed = None
        for index, item in enumerate(value):
            normalized = normalize_canonical_wire(item)
            if normalized is not item:
                if changed is None:
                    changed = list(value)
                changed[index] = normalized
        return value if changed is None else changed
    if type(value) is tuple:
        return [normalize_canonical_wire(item) for item in value]
    return json.loads(canonical_json(value))


@dataclass(frozen=True)
class ScientificResearchEvent:
    """One typed, replayable RESEARCH-ONLY transition over the existing portfolio.

    Neither this event nor a local exact arithmetic receipt constitutes a
    PDE theorem, an independently attested world measurement or a canonical
    scientific law. Promotion remains with the existing verification owners.
    """

    sequence: int
    previous_event_digest: str | None
    event_type: str
    delta: Mapping[str, Any]
    result_projection_digest: str
    idempotency_key: str | None = None
    request_digest: str | None = None

    schema = "atlas-scientific-research-event/v1"
    effect_class = "RESEARCH_PORTFOLIO_ONLY"
    evidence_scope = "RESEARCH_LOCAL_NOT_A_THEOREM"

    def __post_init__(self) -> None:
        if self.sequence < 1:
            raise ValueError("scientific event sequence must be positive")
        if not self.event_type or not self.event_type.replace("_", "").isalnum():
            raise ValueError("invalid scientific event type")
        if not self.delta or not isinstance(self.delta, Mapping):
            raise ValueError("scientific event requires a nonempty state delta")
        if len(self.result_projection_digest) != 64:
            raise ValueError("scientific event requires a SHA256 projection digest")
        if self.idempotency_key is not None and not 1 <= len(self.idempotency_key) <= 160:
            raise ValueError("invalid scientific event idempotency key")
        if self.idempotency_key is not None and not self.request_digest:
            raise ValueError("idempotent event must bind the frozen request")

    def seal(self) -> dict[str, Any]:
        payload = {
            "schema": self.schema,
            "sequence": self.sequence,
            "previous_event_digest": self.previous_event_digest,
            "event_type": self.event_type,
            "effect_class": self.effect_class,
            "evidence_scope": self.evidence_scope,
            "idempotency_key": self.idempotency_key,
            "request_digest": self.request_digest,
            "delta": dict(self.delta),
            "result_projection_digest": self.result_projection_digest,
        }
        return {**payload, "digest": stream_digest_payload(payload)}


@dataclass(frozen=True)
class ScientificWorldReport:
    """Lossless, integrity-checked postfreeze report; NEVER WORLD attestation.

    A producing scientific organ's name and checksum establish provenance of
    a *claim*, not authenticity of an external measurement. Promotion remains
    exclusively with the existing independent scientific verifier.
    """

    source_receipt: Mapping[str, Any]

    schema = "atlas-scientific-world-report/v1"
    source_owners = frozenset({
        "PHI-LONG-HORIZON-BLIND-SCIENTIFIC-CYCLE/1.0.0",
        "CANDIDATE-WORLD-BINDING/1.3.0",
    })

    def seal(self) -> dict[str, Any]:
        source = dict(self.source_receipt)
        supplied = source.pop("digest", None)
        cid = str(source.get("candidate_id") or "").strip()
        world = str(source.get("world_id") or source.get("environment_id")
                    or source.get("dataset_id") or "").strip()
        owner = str(source.get("owner") or "")
        if (not cid or not world or owner not in self.source_owners
                or supplied != digest_payload(source)):
            raise ValueError("world source receipt has invalid provenance or checksum")
        native = {**source, "digest": supplied}
        payload = {
            "schema": self.schema,
            "candidate_id": cid,
            "world_id": world,
            "world_kind": str(source.get("world_kind", "UNSPECIFIED")),
            "reported_status": str(source.get("status", "UNRESOLVED")),
            "source_owner": owner,
            "source_receipt": native,
            "source_receipt_digest": supplied,
            "measurement_digest": source.get("measurement_digest"),
            "frozen_experiment_digest": source.get("epoch_freeze_digest"),
            "evidence_scope": "UNATTESTED_SOURCE_RECEIPT",
            "independent_world_attestation": False,
            "canonical_law_promotion": False,
            "digest": supplied,  # stable idempotency identity of the native report
        }
        return payload

    @classmethod
    def verify(cls, record: Mapping[str, Any]) -> None:
        if not isinstance(record.get("source_receipt"), Mapping):
            raise ValueError("scientific world report requires native source receipt")
        expected = cls(record["source_receipt"]).seal()
        if dict(record) != expected:
            raise ValueError("scientific world report binding or claim boundary mismatch")


@dataclass(frozen=True)
class ScientificComputationReceipt:
    """A verifiable local computation linked to one research candidate.

    This is a reference to an already executed mathematical owner, not a
    replacement solver and not an independent WORLD attestation. The original
    owner's sealed receipt remains authoritative and fully recoverable.
    """

    owner_id: str
    operation: str
    input_digest: str
    native_receipt_digest: str
    candidate_id: str
    candidate_digest: str
    open_obligations_digest: str
    frozen_action_frontier_digest: str | None = None
    externally_selected_action_id: str | None = None

    schema = "atlas-scientific-computation/v1"

    @staticmethod
    def _sha(value: str) -> bool:
        return bool(re.fullmatch(r"[0-9a-f]{64}", str(value)))

    def __post_init__(self) -> None:
        if not self.owner_id or not self.operation or not self.candidate_id:
            raise ValueError("scientific computation requires owner, operation and candidate")
        for name in ("input_digest", "native_receipt_digest", "candidate_digest",
                     "open_obligations_digest"):
            if not self._sha(getattr(self, name)):
                raise ValueError("scientific computation has invalid digest: " + name)
        if self.frozen_action_frontier_digest is not None and not self._sha(self.frozen_action_frontier_digest):
            raise ValueError("invalid frozen action frontier digest")
        if self.externally_selected_action_id is not None and self.frozen_action_frontier_digest is None:
            raise ValueError("external selection requires frozen frontier binding")

    def seal(self) -> dict[str, Any]:
        payload = {
            "schema": self.schema,
            "owner_id": self.owner_id,
            "operation": self.operation,
            "input_digest": self.input_digest,
            "native_receipt_digest": self.native_receipt_digest,
            "candidate_id": self.candidate_id,
            "candidate_digest": self.candidate_digest,
            "open_obligations_digest": self.open_obligations_digest,
            "frozen_action_frontier_digest": self.frozen_action_frontier_digest,
            "externally_selected_action_id": self.externally_selected_action_id,
            "evidence_scope": "RESEARCH_LOCAL_COMPUTATION",
            "independent_world_attestation": False,
            "canonical_law_promotion": False,
            "pde_theorem_proved": False,
        }
        return {**payload, "digest": digest_payload(payload)}

    @classmethod
    def verify(cls, record: Mapping[str, Any], *, candidate: Mapping[str, Any]) -> None:
        body = {k: v for k, v in record.items() if k != "digest"}
        if record.get("schema") != cls.schema or record.get("digest") != digest_payload(body):
            raise ValueError("scientific computation receipt integrity mismatch")
        if (record.get("candidate_id") != candidate.get("candidate_id")
                or record.get("candidate_digest") != candidate.get("digest")
                or record.get("open_obligations_digest") != digest_payload(candidate.get("proof_obligations", ()))):
            raise ValueError("scientific computation candidate/obligation binding mismatch")
        if any(record.get(k) is not False for k in
               ("independent_world_attestation", "canonical_law_promotion", "pde_theorem_proved")):
            raise ValueError("research computation cannot promote world evidence or a theorem")
        expected = cls(
            owner_id=str(record.get("owner_id", "")), operation=str(record.get("operation", "")),
            input_digest=str(record.get("input_digest", "")),
            native_receipt_digest=str(record.get("native_receipt_digest", "")),
            candidate_id=str(record.get("candidate_id", "")),
            candidate_digest=str(record.get("candidate_digest", "")),
            open_obligations_digest=str(record.get("open_obligations_digest", "")),
            frozen_action_frontier_digest=record.get("frozen_action_frontier_digest"),
            externally_selected_action_id=record.get("externally_selected_action_id"),
        ).seal()
        if dict(record) != expected:
            raise ValueError("scientific computation fields or evidence scope were altered")


class AxisValueKind(str, Enum):
    ENUM = "ENUM"
    HIERARCHICAL_ENUM = "HIERARCHICAL_ENUM"
    MULTI_ENUM = "MULTI_ENUM"
    BOOLEAN = "BOOLEAN"
    INTEGER = "INTEGER"
    RATIONAL = "RATIONAL"
    CONTINUOUS_RANGE = "CONTINUOUS_RANGE"
    DIMENSION_VECTOR = "DIMENSION_VECTOR"
    SYMBOLIC_EXPRESSION = "SYMBOLIC_EXPRESSION"
    ONTOLOGY_REFERENCE = "ONTOLOGY_REFERENCE"
    GRAPH_REFERENCE = "GRAPH_REFERENCE"
    DISTRIBUTION = "DISTRIBUTION"
    TEXT = "TEXT"


class EpistemicState(str, Enum):
    ESTABLISHED = "ESTABLISHED_LAW"
    THEORETICAL = "THEORETICAL"
    EMPIRICAL = "EXPERIMENTALLY_CONFIRMED"
    PHENOMENOLOGICAL = "PHENOMENOLOGICAL"
    HYPOTHESIS = "HYPOTHESIS"
    DERIVED_COMPOSITE = "DERIVED_COMPOSITE_MODEL"
    PENDING_PROPOSAL = "PENDING_PROPOSAL"
    PENDING_BRIDGE = "PENDING_BRIDGE"
    PENDING_NORMALIZATION = "PENDING_NORMALIZATION"
    PENDING_CELL_ASSIGNMENT = "PENDING_CELL_ASSIGNMENT"
    REJECTED = "REJECTED"


class ScientificObjectClass(str, Enum):
    SCIENTIFIC_QUANTITY = "SCIENTIFIC_QUANTITY"
    STATE = "STATE"
    OBSERVABLE = "OBSERVABLE"
    PARAMETER = "PARAMETER"
    CONSTANT = "CONSTANT"
    RATE_OR_FLOW = "RATE_OR_FLOW"
    INPUT_PORT = "INPUT_PORT"
    OUTPUT_PORT = "OUTPUT_PORT"
    OPERATOR = "OPERATOR"
    LATENT_OBJECT = "LATENT_OBJECT"
    DIMENSIONLESS_OBSERVABLE = "DIMENSIONLESS_OBSERVABLE"


class ScientificSymbolRole(str, Enum):
    STATE = "STATE"
    OBSERVABLE = "OBSERVABLE"
    PARAMETER = "PARAMETER"
    CONSTANT = "CONSTANT"
    RATE_OR_FLOW = "RATE_OR_FLOW"
    INPUT = "INPUT"
    OUTPUT = "OUTPUT"
    OPERATOR = "OPERATOR"
    LATENT = "LATENT"
    SCIENTIFIC_QUANTITY = "SCIENTIFIC_QUANTITY"
    LEGACY_UNTYPED = "LEGACY_UNTYPED"


class ScienceAtlasDefectClass(str, Enum):
    CLOSURE_HOLE = "CLOSURE_HOLE"
    OPERATOR_HOLE = "OPERATOR_HOLE"
    BOUNDARY_GAUGE_GAP = "BOUNDARY_GAUGE_GAP"
    BRIDGE_HOLE = "BRIDGE_HOLE"
    SEMANTIC_META_AXIS_GAP = "SEMANTIC_META_AXIS_GAP"
    OBJECT_ONTOLOGY_HOLE = "OBJECT_ONTOLOGY_HOLE"
    AXIS_GENESIS_CANDIDATE = "AXIS_GENESIS_CANDIDATE"
    OBSERVER_GAP = "OBSERVER_GAP"
    IDENTIFIABILITY_GAP = "IDENTIFIABILITY_GAP"
    FRONTIER_DEFECT = "FRONTIER_DEFECT"


class EpistemicKnowledgeKind(str, Enum):
    FACT = "FACT"
    EMPIRICAL_RELATION = "EMPIRICAL_RELATION"
    MODEL = "MODEL"
    THEOREM = "THEOREM"
    STRUCTURAL_ANALOGY = "STRUCTURAL_ANALOGY"
    TYPED_BRIDGE = "TYPED_BRIDGE"
    ACTIVE_HYPOTHESIS = "ACTIVE_HYPOTHESIS"
    RADICAL_HYPOTHESIS = "RADICAL_HYPOTHESIS"
    SPECULATION = "SPECULATION"
    UNRESOLVED_DEFECT = "UNRESOLVED_DEFECT"
    IDENTIFIABILITY_GAP = "IDENTIFIABILITY_GAP"
    CANDIDATE_LAW = "CANDIDATE_LAW"
    FALSIFIED = "FALSIFIED"


@dataclass(frozen=True)
class DimensionVector:
    """Seven-base-dimension SI exponent vector (L, M, T, I, Θ, N, J)."""

    length: str = "0"
    mass: str = "0"
    time: str = "0"
    current: str = "0"
    temperature: str = "0"
    amount: str = "0"
    luminous_intensity: str = "0"

    def as_tuple(self) -> Tuple[str, ...]:
        return (
            self.length,
            self.mass,
            self.time,
            self.current,
            self.temperature,
            self.amount,
            self.luminous_intensity,
        )


@dataclass(frozen=True)
class ContinuousRange:
    minimum: float | None
    maximum: float | None
    unit: str | None = None
    minimum_inclusive: bool = True
    maximum_inclusive: bool = True

    def validate(self) -> None:
        if self.minimum is not None and self.maximum is not None and self.minimum > self.maximum:
            raise ValueError("continuous range minimum exceeds maximum")


@dataclass(frozen=True)
class AxisDefinition:
    axis_id: str
    domain: str
    description_ru: str
    value_kind: AxisValueKind = AxisValueKind.TEXT
    allowed_values: Tuple[str, ...] = ()
    required_for: Tuple[str, ...] = ()
    forbidden_for: Tuple[str, ...] = ()
    provenance: str = "PDF_TASK_V2_6"

    def validate_value(self, value: Any) -> None:
        if self.value_kind in {AxisValueKind.ENUM, AxisValueKind.HIERARCHICAL_ENUM} and self.allowed_values:
            if str(value) not in self.allowed_values:
                raise ValueError(f"{self.axis_id}: unsupported value {value!r}")
        if self.value_kind == AxisValueKind.MULTI_ENUM and self.allowed_values:
            values = value if isinstance(value, (list, tuple, set)) else (value,)
            invalid = [str(v) for v in values if str(v) not in self.allowed_values]
            if invalid:
                raise ValueError(f"{self.axis_id}: unsupported values {invalid!r}")
        if self.value_kind == AxisValueKind.CONTINUOUS_RANGE:
            if isinstance(value, Mapping):
                ContinuousRange(**value).validate()
            elif isinstance(value, ContinuousRange):
                value.validate()
            else:
                raise TypeError(f"{self.axis_id}: expected ContinuousRange or mapping")


@dataclass(frozen=True)
class AxisProfile:
    entity_kind: str
    applicable_axes: Tuple[str, ...]
    required_axes: Tuple[str, ...] = ()
    forbidden_axes: Tuple[str, ...] = ()


@dataclass(frozen=True)
class AxisConstraint:
    constraint_id: str
    description_ru: str
    expression: str


@dataclass(frozen=True)
class DomainAxisRegistry:
    domain_id: str
    schema_version: str
    description_ru: str
    axes: Mapping[str, AxisDefinition]
    entity_profiles: Mapping[str, AxisProfile] = field(default_factory=dict)
    constraints: Tuple[AxisConstraint, ...] = ()
    domain_role: str = "natural_science"

    @property
    def axis_count(self) -> int:
        return len(self.axes)

    @property
    def digest(self) -> str:
        return digest_payload(dataclasses.asdict(self))

    def validate_coordinate(self, coordinates: Mapping[str, Any], entity_kind: str | None = None) -> None:
        unknown = sorted(set(coordinates) - set(self.axes))
        if unknown:
            raise ValueError(f"{self.domain_id}: unregistered axes {unknown}")
        for axis_id, value in coordinates.items():
            self.axes[axis_id].validate_value(value)
        if entity_kind and entity_kind in self.entity_profiles:
            profile = self.entity_profiles[entity_kind]
            missing = sorted(set(profile.required_axes) - set(coordinates))
            forbidden = sorted(set(profile.forbidden_axes) & set(coordinates))
            inapplicable = sorted(set(coordinates) - set(profile.applicable_axes))
            if missing:
                raise ValueError(f"{entity_kind}: missing required axes {missing}")
            if forbidden:
                raise ValueError(f"{entity_kind}: forbidden axes present {forbidden}")
            if inapplicable:
                raise ValueError(f"{entity_kind}: inapplicable axes present {inapplicable}")


_TOKEN_RE = re.compile(
    r"\\[A-Za-z]+|[A-Za-z_][A-Za-z0-9_]*|[Α-Ωα-ωϑϕϖℏ∞∂∇]+|"
    r"\d+(?:\.\d+)?(?:[eE][+-]?\d+)?|<=|>=|!=|:=|->|→|↔|"
    r"[+\-*/^_=<>±×·:,;|&]|[()\[\]{}]|\S"
)


@dataclass(frozen=True)
class ASTNode:
    kind: str
    value: str = ""
    children: Tuple["ASTNode", ...] = ()


@dataclass(frozen=True)
class OperatorScopeIR:
    """Semantic scope of an operator, not merely its printed symbols.

    D: domain, C: codomain, mu: measure, dagger: adjoint/boundary
    structure, tau: topology used for limiting operations.
    """

    domain_definition: str = "UNRESOLVED_DOMAIN"
    codomain_definition: str = "UNRESOLVED_CODOMAIN"
    measure: str = "UNRESOLVED_MEASURE"
    adjoint_structure: str = "UNRESOLVED_ADJOINT"
    limit_topology: str = "UNRESOLVED_LIMIT_TOPOLOGY"
    status: str = "STRUCTURAL_SCOPE_ONLY"
    assumptions: Tuple[str, ...] = ()
    digest: str = ""

    def finalized(self) -> "OperatorScopeIR":
        payload = dataclasses.asdict(self)
        payload["digest"] = ""
        return dataclasses.replace(self, digest=digest_payload(payload))

    @classmethod
    def for_expression(cls, expression_kind: str) -> "OperatorScopeIR":
        return cls(
            domain_definition=f"typed arguments admitted by expression_kind={expression_kind}",
            codomain_definition=f"typed result admitted by expression_kind={expression_kind}",
            measure="NOT_APPLICABLE_OR_NOT_YET_LOWERED",
            adjoint_structure="NOT_APPLICABLE_OR_NOT_YET_LOWERED",
            limit_topology="NOT_APPLICABLE_OR_NOT_YET_LOWERED",
            status="STRUCTURAL_SCOPE_ONLY",
        ).finalized()


@dataclass(frozen=True)
class SharedBinding:
    binding_id: str
    occurrences: Tuple[str, ...]
    relation: str = "IDENTICAL_VARIABLE"
    status: str = "DECLARED"


@dataclass(frozen=True)
class SharedBindingGraph:
    """Graph of symbol/index occurrences that must denote one shared variable."""

    nodes: Tuple[str, ...] = ()
    bindings: Tuple[SharedBinding, ...] = ()
    free_indices: Tuple[str, ...] = ()
    bound_indices: Tuple[str, ...] = ()
    status: str = "NO_CROSS_EXPRESSION_BINDINGS_DECLARED"
    digest: str = ""

    def validate(self) -> None:
        node_set = set(self.nodes)
        seen_ids: set[str] = set()
        for binding in self.bindings:
            if not binding.binding_id or binding.binding_id in seen_ids:
                raise ValueError("SharedBindingGraph requires unique non-empty binding IDs")
            seen_ids.add(binding.binding_id)
            if len(binding.occurrences) < 2:
                raise ValueError(f"binding {binding.binding_id} must join at least two occurrences")
            if not set(binding.occurrences).issubset(node_set):
                raise ValueError(f"binding {binding.binding_id} references undeclared nodes")
        if set(self.free_indices) & set(self.bound_indices):
            raise ValueError("an index cannot be simultaneously free and bound")

    def finalized(self) -> "SharedBindingGraph":
        self.validate()
        payload = dataclasses.asdict(self)
        payload["digest"] = ""
        return dataclasses.replace(self, digest=digest_payload(payload))

    def has_shared_occurrences(self, *occurrences: str) -> bool:
        requested = set(occurrences)
        return any(requested.issubset(set(binding.occurrences)) for binding in self.bindings)

    @classmethod
    def structural(cls, symbols: Sequence[str]) -> "SharedBindingGraph":
        return cls(nodes=tuple(sorted(set(symbols)))).finalized()


@dataclass(frozen=True)
class DistributionWavefrontIR:
    """Distributional type and microlocal admissibility contract."""

    distribution_space: str = "NOT_DISTRIBUTIONAL_OR_NOT_DECLARED"
    wavefront_description: str = "NOT_COMPUTED"
    operations: Tuple[str, ...] = ()
    pullback_map: str = "NOT_APPLICABLE"
    pushforward_map: str = "NOT_APPLICABLE"
    tensor_product_status: str = "NOT_APPLICABLE"
    product_condition: str = "NOT_APPLICABLE"
    product_status: str = "NOT_APPLICABLE"
    status: str = "STRUCTURAL_ONLY"
    digest: str = ""

    def finalized(self) -> "DistributionWavefrontIR":
        payload = dataclasses.asdict(self)
        payload["digest"] = ""
        return dataclasses.replace(self, digest=digest_payload(payload))

    @staticmethod
    def hormander_product_allowed(
        left_covectors: Sequence[Tuple[float, ...]],
        right_covectors: Sequence[Tuple[float, ...]],
        *,
        tolerance: float = 1e-12,
    ) -> bool:
        """Finite certificate for the no-opposite-covectors sufficient condition.

        This checks supplied covector samples only. It is not a proof that a full
        analytic wavefront set has been exhaustively computed.
        """
        for left in left_covectors:
            for right in right_covectors:
                if len(left) != len(right):
                    raise ValueError("wavefront covectors must have equal dimension")
                if all(abs(float(a) + float(b)) <= tolerance for a, b in zip(left, right)):
                    return False
        return True

    @classmethod
    def structural(cls, expression_kind: str) -> "DistributionWavefrontIR":
        return cls(
            distribution_space=f"not lowered from expression_kind={expression_kind}",
            status="STRUCTURAL_ONLY",
        ).finalized()


@dataclass(frozen=True)
class ProofObligationNode:
    node_id: str
    description_ru: str
    depends_on: Tuple[str, ...] = ()
    status: str = "OPEN"
    evidence_ids: Tuple[str, ...] = ()


@dataclass(frozen=True)
class ProofObligationGraph:
    graph_id: str
    nodes: Tuple[ProofObligationNode, ...]
    status: str = "OPEN"
    digest: str = ""

    def validate(self) -> None:
        ids = [node.node_id for node in self.nodes]
        if len(ids) != len(set(ids)) or not ids:
            raise ValueError("ProofObligationGraph requires unique non-empty nodes")
        known = set(ids)
        if any(dep not in known for node in self.nodes for dep in node.depends_on):
            raise ValueError("proof obligation references an unknown dependency")
        graph = {node.node_id: set(node.depends_on) for node in self.nodes}
        temporary: set[str] = set()
        permanent: set[str] = set()
        def visit(node_id: str) -> None:
            if node_id in permanent:
                return
            if node_id in temporary:
                raise ValueError("ProofObligationGraph contains a cycle")
            temporary.add(node_id)
            for dep in graph[node_id]:
                visit(dep)
            temporary.remove(node_id)
            permanent.add(node_id)
        for node_id in ids:
            visit(node_id)

    def finalized(self) -> "ProofObligationGraph":
        self.validate()
        payload = dataclasses.asdict(self)
        payload["digest"] = ""
        return dataclasses.replace(self, digest=digest_payload(payload))


@dataclass(frozen=True)
class LimitPath:
    path_id: str
    regulator_order: Tuple[str, ...]
    schedule: str
    endpoint: str
    status: str = "NOT_RUN"


@dataclass(frozen=True)
class LimitProtocol:
    protocol_id: str
    regulators: Tuple[str, ...]
    cofinal_paths: Tuple[LimitPath, ...]
    tail_estimate_status: str
    path_independence_status: str
    precision_switch_policy: str
    claim_scope: str
    status: str = "OPEN"
    digest: str = ""

    def validate(self) -> None:
        path_ids = [path.path_id for path in self.cofinal_paths]
        if len(path_ids) != len(set(path_ids)) or not path_ids:
            raise ValueError("LimitProtocol requires unique non-empty cofinal paths")
        if self.claim_scope == "REGULATOR_INDEPENDENT_LIMIT" and len(self.cofinal_paths) < 2:
            raise ValueError("regulator-independent claims require multiple cofinal paths")
        regulator_set = set(self.regulators)
        for path in self.cofinal_paths:
            if not set(path.regulator_order).issubset(regulator_set):
                raise ValueError(f"limit path {path.path_id} uses an unregistered regulator")

    def finalized(self) -> "LimitProtocol":
        self.validate()
        payload = dataclasses.asdict(self)
        payload["digest"] = ""
        return dataclasses.replace(self, digest=digest_payload(payload))


@dataclass(frozen=True)
class PrimarySourceEntry:
    source_id: str
    identifier_type: str
    identifier: str
    version: str
    snapshot_date: str
    formula_signature: str
    claim_scope: str


@dataclass(frozen=True)
class PrimarySourceLedger:
    ledger_id: str
    entries: Tuple[PrimarySourceEntry, ...]
    external_novelty_status: str = "NOT_SEARCHED"
    status: str = "PARTIAL"
    digest: str = ""

    def validate(self) -> None:
        ids = [entry.source_id for entry in self.entries]
        if len(ids) != len(set(ids)):
            raise ValueError("PrimarySourceLedger source IDs must be unique")
        for entry in self.entries:
            if not all((entry.source_id, entry.identifier_type, entry.identifier, entry.version, entry.snapshot_date, entry.formula_signature)):
                raise ValueError("primary source entries require identifier, version, snapshot and formula signature")

    def finalized(self) -> "PrimarySourceLedger":
        self.validate()
        payload = dataclasses.asdict(self)
        payload["digest"] = ""
        return dataclasses.replace(self, digest=digest_payload(payload))


@dataclass(frozen=True)
class ExpressionIR:
    """Typed expression with explicit operator, binding and distributional scope."""

    source: str
    canonical: str
    expression_kind: str
    ast: ASTNode
    symbols: Tuple[str, ...]
    operator_scope: OperatorScopeIR = field(default_factory=lambda: OperatorScopeIR.for_expression("symbolic_expression"))
    binding_graph: SharedBindingGraph = field(default_factory=lambda: SharedBindingGraph.structural(()))
    distribution_wavefront: DistributionWavefrontIR = field(default_factory=lambda: DistributionWavefrontIR.structural("symbolic_expression"))
    semantic_level: str = "STRUCTURAL_TYPED_AST_WITH_FORMAL_SCOPE"
    parse_status: str = "PASS"
    digest: str = ""

    @staticmethod
    def _leaf(token: str) -> ASTNode:
        if token.startswith("\\"):
            kind = "COMMAND"
        elif re.fullmatch(r"\d+(?:\.\d+)?(?:[eE][+-]?\d+)?", token):
            kind = "NUMBER"
        elif re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*|[Α-Ωα-ωϑϕϖℏ∞∂∇]+", token):
            kind = "SYMBOL"
        elif token in {"+", "-", "*", "/", "^", "_", "=", "<", ">", "±", "×", "·", ":", ",", ";", "|", "&", "<=", ">=", "!=", ":=", "->", "→", "↔"}:
            kind = "OPERATOR"
        else:
            kind = "TEXT"
        return ASTNode(kind=kind, value=token)

    @classmethod
    def from_source(
        cls,
        source: str,
        expression_kind: str = "symbolic_expression",
        *,
        operator_scope: OperatorScopeIR | None = None,
        binding_graph: SharedBindingGraph | None = None,
        distribution_wavefront: DistributionWavefrontIR | None = None,
    ) -> "ExpressionIR":
        raw = str(source or "").strip()
        if not raw:
            raise ValueError("formula source is empty")
        tokens = _TOKEN_RE.findall(raw)
        if not tokens:
            raise ValueError("formula contains no tokens")
        pairs = {"(": ")", "[": "]", "{": "}"}
        closers = {v: k for k, v in pairs.items()}
        stack: List[Tuple[str, List[ASTNode]]] = [("ROOT", [])]
        for token in tokens:
            if token in pairs:
                stack.append((token, []))
            elif token in closers:
                if len(stack) == 1 or stack[-1][0] != closers[token]:
                    raise ValueError(f"unbalanced delimiter {token!r}")
                opener, children = stack.pop()
                stack[-1][1].append(ASTNode(kind="GROUP", value=opener + token, children=tuple(children)))
            else:
                stack[-1][1].append(cls._leaf(token))
        if len(stack) != 1:
            raise ValueError(f"unclosed delimiter {stack[-1][0]!r}")
        canonical = " ".join(tokens)
        ast = ASTNode(kind="ROOT", children=tuple(stack[0][1]))
        symbol_values = sorted({
            n.value for n in _walk_nodes(ast) if n.kind in {"SYMBOL", "COMMAND"}
        })
        scope = (operator_scope or OperatorScopeIR.for_expression(expression_kind))
        bindings = (binding_graph or SharedBindingGraph.structural(symbol_values))
        distribution = (distribution_wavefront or DistributionWavefrontIR.structural(expression_kind))
        # Re-finalize supplied nested contracts if callers omitted their digests.
        if not scope.digest:
            scope = scope.finalized()
        if not bindings.digest:
            bindings = bindings.finalized()
        if not distribution.digest:
            distribution = distribution.finalized()
        temp = cls(
            source=raw,
            canonical=canonical,
            expression_kind=expression_kind,
            ast=ast,
            symbols=tuple(symbol_values),
            operator_scope=scope,
            binding_graph=bindings,
            distribution_wavefront=distribution,
        )
        object.__setattr__(temp, "digest", digest_payload({k: v for k, v in dataclasses.asdict(temp).items() if k != "digest"}))
        return temp


def _walk_nodes(node: ASTNode) -> Iterable[ASTNode]:
    yield node
    for child in node.children:
        yield from _walk_nodes(child)


@dataclass(frozen=True)
class SymbolRecord:
    symbol_id: str
    display: str
    role: str
    quantity_id: str | None = None
    unit: str | None = None
    dimension: DimensionVector | None = None
    meaning_ru: str = ""
    provenance: str = ""


@dataclass(frozen=True)
class QuantityRecord:
    quantity_id: str
    name_ru: str
    dimension: DimensionVector
    canonical_unit: str
    ontology_reference: str | None = None


@dataclass(frozen=True)
class ParameterRecord:
    parameter_id: str
    name_ru: str
    symbol: str
    dimension: DimensionVector
    canonical_unit: str = "1"
    parameter_class: str = "MODEL_PARAMETER"
    domain_scope: Tuple[str, ...] = ()
    operational_definition: str = ""
    provenance: str = ""


@dataclass(frozen=True)
class EpistemicCertificate:
    certificate_id: str
    knowledge_kind: str
    proof_grade: str
    evidence_grade: str
    provenance_grade: str
    novelty_grade: str
    identifiability_grade: str
    prediction_grade: str = "NOT_EVALUATED"
    claim_boundary: Mapping[str, Any] = field(default_factory=dict)
    evidence_digests: Tuple[str, ...] = ()
    digest: str = ""

    def finalized(self) -> "EpistemicCertificate":
        payload = dataclasses.asdict(self)
        payload["digest"] = ""
        return dataclasses.replace(self, digest=digest_payload(payload))


@dataclass(frozen=True)
class FrontierDefectRecord:
    defect_id: str
    defect_class: str
    chart_ids: Tuple[str, ...]
    unresolved_relation: str
    constraints: Tuple[str, ...] = ()
    residuals: Tuple[str, ...] = ()
    admitted_operator_closure_status: str = "NOT_EVALUATED"
    bridge_support: Tuple[str, ...] = ()
    validity_conditions: Tuple[str, ...] = ()
    prior_art_status: str = "NOT_SCREENED"
    identifiability_status: str = "NOT_EVALUATED"
    evidence_status: str = "UNRESOLVED"
    information_gain_score: float | None = None
    claim_boundary: Mapping[str, Any] = field(default_factory=dict)
    digest: str = ""

    def finalized(self) -> "FrontierDefectRecord":
        payload = dataclasses.asdict(self)
        payload["digest"] = ""
        return dataclasses.replace(self, digest=digest_payload(payload))


@dataclass(frozen=True)
class AtlasSnapshotRecord:
    snapshot_id: str
    object_registry_digest: str
    law_registry_digest: str
    operator_registry_digest: str
    chart_registry_digest: str
    bridge_registry_digest: str
    axis_registry_digest: str
    defect_registry_digest: str
    observer_registry_digest: str
    evidence_registry_digest: str
    prospective_freeze_digest: str = ""
    replay_contract: str = "EXACT_DIGEST_BOUND_REPLAY"
    digest: str = ""

    def finalized(self) -> "AtlasSnapshotRecord":
        payload = dataclasses.asdict(self)
        payload["digest"] = ""
        return dataclasses.replace(self, digest=digest_payload(payload))


@dataclass(frozen=True)
class ConstantRecord:
    constant_id: str
    symbol: str
    name_ru: str
    value: str
    unit: str
    dimension: DimensionVector
    value_type: str
    constant_class: str
    standard_uncertainty: str | None
    covariance_group: str | None
    edition: str
    valid_from: str | None
    source_id: str
    source_digest: str
    derivation_expression: str | None = None
    depends_on: Tuple[str, ...] = ()
    independence_status: str = "INDEPENDENT_MEASURED_OR_DEFINED"
    scope: str = "UNIVERSAL"
    fit_status: str = "NOT_A_FIT_PARAMETER"


@dataclass(frozen=True)
class MeasurementRecord:
    measurement_id: str
    observable_id: str
    value: str
    unit: str
    uncertainty_id: str | None
    method: str
    conditions: Mapping[str, Any]
    source_id: str


@dataclass(frozen=True)
class UncertaintyRecord:
    uncertainty_id: str
    model: str
    standard_uncertainty: str | None
    covariance_group: str | None
    confidence_level: float | None = None


@dataclass(frozen=True)
class SourceManifest:
    source_id: str
    title: str
    source_type: str
    edition: str
    location: str
    sha256: str
    declared_records: Mapping[str, int]
    processed_records: Mapping[str, int]
    source_families: Tuple[Mapping[str, str], ...] = ()
    record_level_bibliography: str = ""
    claim_boundary: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class EvidenceRecord:
    evidence_id: str
    owner_id: str
    evidence_type: str
    claim_level: str
    source_ids: Tuple[str, ...]
    validity_domain: str
    falsification_criterion: str
    status: str
    digest: str = ""


@dataclass(frozen=True)
class ProjectionRecord:
    projection_id: str
    source_owner_id: str
    target_cell_id: str
    transformation: ExpressionIR
    assumptions: Tuple[str, ...] = ()


@dataclass(frozen=True)
class CellOccupancy:
    cell_id: str
    domain_id: str
    coordinates: Mapping[str, Any]
    occupant_owner_ids: Tuple[str, ...]
    schema_digest: str


@dataclass(frozen=True)
class DomainBridge:
    bridge_id: str
    source_domains: Tuple[str, ...]
    input_entity_types: Tuple[str, ...]
    output_entity_type: str
    mapping_rules: Tuple[str, ...]
    dimensional_contract: str
    assumptions: Tuple[str, ...]
    validity_conditions: Tuple[str, ...]
    composition_ast: ExpressionIR
    controlled_limits: Tuple[str, ...]
    status: str = "ACTIVE"


@dataclass(frozen=True)
class CrossDomainComposition:
    composition_id: str
    input_owner_ids: Tuple[str, ...]
    bridge_ids: Tuple[str, ...]
    result_formula: ExpressionIR
    assumptions: Tuple[str, ...]
    validation_status: str


@dataclass(frozen=True)
class LawPassport:
    owner_id: str
    name_ru: str
    domain_id: str
    entity_kind: str
    formula: ExpressionIR
    scientific_coordinate: Mapping[str, Any]
    quantity_semantics: Mapping[str, Any]
    epistemic_state: str
    provenance: Mapping[str, Any]
    home_cell_id: str
    symbols: Tuple[SymbolRecord, ...] = ()
    constants: Tuple[str, ...] = ()
    assumptions: Tuple[str, ...] = ()
    validity_domain: str = ""
    controlled_limits: Tuple[str, ...] = ()
    observables: Tuple[str, ...] = ()
    uncertainty_model: str = "NOT_DECLARED"
    projection_ids: Tuple[str, ...] = ()
    digest: str = ""

    def finalized(self) -> "LawPassport":
        payload = dataclasses.asdict(self)
        payload["digest"] = ""
        return dataclasses.replace(self, digest=digest_payload(payload))


@dataclass(frozen=True)
class ComputationalMethodPassport:
    """Machine-readable passport for an established computational method.

    This object is deliberately separate from ``LawPassport``: a numerical
    representation or contraction algorithm is not a law of nature.
    """

    method_id: str
    name_ru: str
    domain_id: str
    method_family: str
    role: str
    scientific_coordinate: Mapping[str, Any]
    capabilities: Tuple[str, ...]
    applicability_rules: Tuple[Mapping[str, Any], ...]
    cost_model: Mapping[str, str]
    error_contract: Mapping[str, str]
    exactness_class: str
    limitations: Tuple[str, ...]
    provenance: Mapping[str, Any]
    epistemic_state: str = "ESTABLISHED_METHOD"
    incompatible_method_ids: Tuple[str, ...] = ()
    exclusive_group: str | None = None
    digest: str = ""

    def finalized(self) -> "ComputationalMethodPassport":
        payload = dataclasses.asdict(self)
        payload["digest"] = ""
        return dataclasses.replace(self, digest=digest_payload(payload))


@dataclass
class GateCertificate:
    """Digest-bound certificate compatible with the existing Φ owner."""

    owner_version: str
    observation_kind: str
    family: str
    checks: Dict[str, bool]
    metrics: Dict[str, float | int | str]
    assumptions: List[str]
    status: str = ""
    digest: str = ""

    def finalize(self) -> "GateCertificate":
        self.status = "PASS" if self.checks and all(self.checks.values()) else "FAIL"
        payload = dataclasses.asdict(self)
        payload["digest"] = ""
        self.digest = digest_payload(payload)
        return self


@dataclass(frozen=True)
class CorpusCoverageCertificate:
    manifest_ids: Tuple[str, ...]
    declared_records: int
    processed_records: int
    missing_owner_ids: Tuple[str, ...]
    unknown_source_ids: Tuple[str, ...]
    status: str
    digest: str


def dataclass_from_dict(cls: type, payload: Mapping[str, Any]) -> Any:
    """Restricted helper for simple persisted records."""
    return cls(**payload)


# Historical wire encoding; existing digests must remain stable.
def legacy_canonical_json(payload: Any) -> str:
    """Historical adapter serialization; do not migrate existing receipt hashes implicitly."""
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=float)

def legacy_payload_digest(payload: Any) -> str:
    return hashlib.sha256(legacy_canonical_json(payload).encode("utf-8")).hexdigest()
