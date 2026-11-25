"""Parser XBRL IDX yang hanya membaca file lokal dan tidak menulis database."""
import argparse
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

from defusedxml import ElementTree as SafeET

MAX_FILE_BYTES = 100 * 1024 * 1024
MAX_FACTS = 250_000
MAX_CONTEXTS = 50_000
MAX_DIMENSIONS_PER_CONTEXT = 100
ENTRY_POINTS = {
    "general_industry",
    "property_industry",
    "infrastructure_industry",
    "financial_and_sharia_industry",
    "securities_industry",
    "insurance_industry",
    "collective_investment_contract",
    "financing_industry",
    "unknown",
}


def local_name(tag):
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def namespace_uri(tag):
    return tag[1:].split("}", 1)[0] if tag.startswith("{") else ""


def qname(value):
    if not value:
        return None
    return value


def parse_timestamp(raw, field):
    try:
        value = datetime.fromisoformat(raw.strip().replace("Z", "+00:00"))
    except (AttributeError, ValueError):
        raise ValueError(f"{field} harus ISO-8601 dengan zona waktu") from None
    if value.utcoffset() is None:
        raise ValueError(f"{field} wajib menyertakan zona waktu")
    return value.astimezone(timezone.utc)


def validate_source_url(raw):
    parsed = urlsplit(raw)
    if (
        not raw
        or len(raw) > 2048
        or any(char.isspace() or ord(char) < 32 for char in raw)
        or parsed.scheme not in ("http", "https")
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
    ):
        raise ValueError("source URL harus berupa URL HTTP(S) spesifik yang valid")
    return raw


def child_text(element, name):
    for child in list(element):
        if local_name(child.tag) == name:
            return (child.text or "").strip()
    return None


def parse_contexts(root):
    """Index XBRLI contexts by unique ID and retain dimensional placement."""
    xbrli = "{http://www.xbrl.org/2003/instance}"
    xbrldi = "{http://xbrl.org/2006/xbrldi}"
    contexts = {}
    for element in root.iter(f"{xbrli}context"):
        context_id = element.attrib.get("id")
        if not context_id:
            raise ValueError("XBRLI context ditemukan tanpa id")
        if context_id in contexts:
            raise ValueError(f"context id duplikat: {context_id}")

        entity_node = element.find(f"{xbrli}entity")
        identifier = entity_node.find(f"{xbrli}identifier") if entity_node is not None else None
        period = element.find(f"{xbrli}period")
        period_data = {"instant": None, "start": None, "end": None, "forever": False}
        if period is not None:
            period_data["instant"] = child_text(period, "instant")
            period_data["start"] = child_text(period, "startDate")
            period_data["end"] = child_text(period, "endDate")
            period_data["forever"] = period.find(f"{xbrli}forever") is not None
        has_instant = bool(period_data["instant"])
        has_duration = bool(period_data["start"] and period_data["end"])
        has_forever = period_data["forever"]
        if sum((has_instant, has_duration, has_forever)) > 1:
            raise ValueError(f"context {context_id}: bentuk periode saling bertentangan")

        dimensions = []
        segment = entity_node.find(f"{xbrli}segment") if entity_node is not None else None
        scenario = element.find(f"{xbrli}scenario")
        for container_name, container in (("segment", segment), ("scenario", scenario)):
            if container is None:
                continue
            for node in list(container):
                if node.tag == f"{xbrldi}explicitMember":
                    dimensions.append({
                        "kind": "explicit",
                        "container": container_name,
                        "dimension_qname": node.attrib.get("dimension"),
                        "member_qname": (node.text or "").strip(),
                    })
                elif node.tag == f"{xbrldi}typedMember":
                    typed_value = next(iter(node), None)
                    dimensions.append({
                        "kind": "typed",
                        "container": container_name,
                        "dimension_qname": node.attrib.get("dimension"),
                        "typed_member_xml": SafeET.tostring(typed_value, encoding="unicode") if typed_value is not None else "",
                    })
                if len(dimensions) > MAX_DIMENSIONS_PER_CONTEXT:
                    raise ValueError(f"context {context_id}: dimensi melebihi batas")

        contexts[context_id] = {
            "context_id": context_id,
            "entity_identifier": (identifier.text or "").strip() if identifier is not None else None,
            "entity_scheme": identifier.attrib.get("scheme") if identifier is not None else None,
            **period_data,
            "period_kind": "instant" if has_instant else "duration" if has_duration else "forever" if has_forever else "invalid_or_missing",
            "dimensions": dimensions,
            "segment_present": segment is not None,
            "scenario_present": scenario is not None,
        }
        if len(contexts) > MAX_CONTEXTS:
            raise ValueError(f"jumlah context melebihi batas {MAX_CONTEXTS}")
    return contexts


def parse_units(root):
    units = {}
    for element in root.iter():
        if local_name(element.tag) != "unit":
            continue
        unit_id = element.attrib.get("id")
        if not unit_id:
            continue
        divide = next((node for node in element if local_name(node.tag) == "divide"), None)
        if divide is not None:
            numerator = next((node for node in divide if local_name(node.tag) == "unitNumerator"), None)
            denominator = next((node for node in divide if local_name(node.tag) == "unitDenominator"), None)
            numerator_measures = [(node.text or "").strip() for node in numerator.iter() if local_name(node.tag) == "measure"] if numerator is not None else []
            denominator_measures = [(node.text or "").strip() for node in denominator.iter() if local_name(node.tag) == "measure"] if denominator is not None else []
            units[unit_id] = f"({' * '.join(numerator_measures)})/({' * '.join(denominator_measures)})"
        else:
            measures = [(node.text or "").strip() for node in element.iter() if local_name(node.tag) == "measure"]
            units[unit_id] = " * ".join(measures) if measures else None
    return units


def parse_instance(path, max_facts=MAX_FACTS):
    size = path.stat().st_size
    if size <= 0 or size > MAX_FILE_BYTES:
        raise ValueError(f"ukuran file harus 1 byte sampai {MAX_FILE_BYTES} byte")
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)

    # defusedxml menolak DTD dan entity expansion; parser tidak mengambil schema/import dari jaringan.
    root = SafeET.parse(str(path)).getroot()
    if local_name(root.tag).lower() != "xbrl":
        raise ValueError("file bukan XBRL instance document (root xbrl tidak ditemukan)")

    contexts = parse_contexts(root)
    units = parse_units(root)
    facts = []
    unresolved_contexts = 0
    unknown_units = 0
    for element in root.iter():
        context_ref = element.attrib.get("contextRef")
        if not context_ref:
            continue
        if len(facts) >= max_facts:
            raise ValueError(f"jumlah fakta melebihi batas {max_facts}")
        unit_ref = element.attrib.get("unitRef")
        raw_value = (element.text or "").strip()
        is_nil = element.attrib.get("{http://www.w3.org/2001/XMLSchema-instance}nil", "false").lower() in ("true", "1")
        numeric_value = None
        if unit_ref and raw_value and not is_nil:
            try:
                parsed = Decimal(raw_value)
                parts = parsed.as_tuple()
                scale = max(-parts.exponent, 0)
                integer_digits = max(len(parts.digits) + parts.exponent, 0)
                # Numeric(38,10) is only a convenience column; raw_value stays lossless.
                if parsed.is_finite() and scale <= 10 and integer_digits <= 28:
                    numeric_value = str(parsed)
            except InvalidOperation:
                pass
        context = contexts.get(context_ref)
        if context is None:
            unresolved_contexts += 1
        if unit_ref and unit_ref not in units:
            unknown_units += 1
        facts.append({
            "fact_index": len(facts) + 1,
            "concept_qname": element.tag,
            "namespace_uri": namespace_uri(element.tag),
            "local_name": local_name(element.tag),
            "context_ref": context_ref,
            "unit_ref": unit_ref,
            "unit_measure": units.get(unit_ref) if unit_ref else None,
            "decimals": element.attrib.get("decimals"),
            "precision": element.attrib.get("precision"),
            "xml_lang": element.attrib.get("{http://www.w3.org/XML/1998/namespace}lang"),
            "is_nil": is_nil,
            "raw_value": raw_value if not is_nil else None,
            "numeric_value": numeric_value,
            "context_resolution": "resolved" if context is not None else "unresolved",
            "context": context,
        })

    if not facts:
        raise ValueError("tidak ditemukan fakta dengan contextRef; pastikan file adalah instance XBRL, bukan taxonomy package atau Inline XBRL HTML")
    return {
        "file_name": path.name,
        "file_size": size,
        "sha256": digest.hexdigest(),
        "taxonomy_namespaces": sorted({fact["namespace_uri"] for fact in facts if fact["namespace_uri"]}),
        "context_count": len(contexts),
        "unit_count": len(units),
        "fact_count": len(facts),
        "unresolved_contexts": unresolved_contexts,
        "unknown_unit_refs": unknown_units,
        "concept_counts": dict(sorted(Counter(fact["concept_qname"] for fact in facts).items())),
        "facts": facts,
    }


def main():
    parser = argparse.ArgumentParser(description="Baca XBRL instance IDX secara lokal (read-only, tanpa koneksi database).")
    parser.add_argument("file", type=Path, help="File instance XBRL XML lokal")
    parser.add_argument("--symbol", required=True, help="Kode emiten, misalnya BBCA")
    parser.add_argument("--source-url", required=True, help="URL dokumen filing resmi")
    parser.add_argument("--available-at", required=True, help="Waktu publikasi dokumen ISO-8601 dengan zona waktu")
    parser.add_argument("--fetched-at", help="Waktu pengambilan ISO-8601; default waktu proses UTC")
    parser.add_argument("--filing-ref", help="ID/nomor filing dari sumber")
    parser.add_argument("--taxonomy-version", default="IDX-2020", help="Label versi taxonomy yang diverifikasi")
    parser.add_argument("--entry-point", choices=sorted(ENTRY_POINTS), default="unknown")
    parser.add_argument("--report-scope", choices=("consolidated", "standalone", "unknown"), default="unknown")
    parser.add_argument("--output", type=Path, help="Simpan hasil ekstraksi JSON untuk inspeksi")
    parser.add_argument("--max-facts", type=int, default=MAX_FACTS)
    args = parser.parse_args()

    symbol = args.symbol.strip().upper()
    if not re.fullmatch(r"[A-Z0-9.^-]{1,16}", symbol):
        raise SystemExit("symbol tidak valid")
    if args.max_facts < 1 or args.max_facts > MAX_FACTS:
        raise SystemExit(f"--max-facts harus 1 sampai {MAX_FACTS}")
    try:
        source_url = validate_source_url(args.source_url.strip())
        available_at = parse_timestamp(args.available_at, "available-at")
        fetched_at = parse_timestamp(args.fetched_at, "fetched-at") if args.fetched_at else datetime.now(timezone.utc)
        if available_at > fetched_at:
            raise ValueError("available-at tidak boleh setelah fetched-at")
        if fetched_at > datetime.now(timezone.utc):
            raise ValueError("fetched-at tidak boleh di masa depan")
        parsed = parse_instance(args.file, args.max_facts)
    except (OSError, ValueError, SafeET.ParseError) as exc:
        raise SystemExit(str(exc)) from None

    result = {
        "document": {
            "symbol": symbol,
            "source_url": source_url,
            "filing_ref": args.filing_ref,
            "available_at": available_at.isoformat(),
            "fetched_at": fetched_at.isoformat(),
            "taxonomy_version": args.taxonomy_version,
            "taxonomy_namespaces": parsed.pop("taxonomy_namespaces"),
            "entry_point": args.entry_point,
            "report_scope": args.report_scope,
            "status": "parsed_unmapped",
            **{key: parsed.pop(key) for key in ("file_name", "file_size", "sha256", "context_count", "unit_count", "fact_count", "unresolved_contexts", "unknown_unit_refs")},
        },
        "extraction": parsed,
        "mapping": {
            "status": "not_applied",
            "note": "Tidak ada pemetaan akun atau konversi metrik otomatis pada tahap ini.",
        },
    }
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
        print(f"Ekstraksi selesai: {result['document']['fact_count']} fakta; output={args.output}")
    else:
        print(rendered)
    print("READ ONLY: tidak ada koneksi atau perubahan database.")


if __name__ == "__main__":
    main()
