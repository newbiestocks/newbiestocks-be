"""Bangun katalog taxonomy XBRL dari ZIP lokal, tanpa ekstraksi file atau akses jaringan."""
import argparse
import io
from collections import defaultdict
from pathlib import PurePosixPath
import posixpath
from urllib.parse import unquote, urlsplit
import hashlib
import json
from pathlib import Path
import zipfile

from defusedxml import ElementTree as SafeET

MAX_ARCHIVE_BYTES = 250 * 1024 * 1024
MAX_MEMBER_BYTES = 50 * 1024 * 1024
MAX_TOTAL_UNCOMPRESSED = 500 * 1024 * 1024
MAX_MEMBERS = 20_000
MAX_CONCEPTS = 100_000
XLINK = "{http://www.w3.org/1999/xlink}"
XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
XBRLI = "{http://www.xbrl.org/2003/instance}"
XBRLDT = "{http://xbrl.org/2005/xbrldt}"
LINK = "{http://www.xbrl.org/2003/linkbase}"
XS = "{http://www.w3.org/2001/XMLSchema}"


def sha256_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def safe_member_name(name):
    path = PurePosixPath(name)
    return not path.is_absolute() and ".." not in path.parts and "\\" not in name


def read_member(archive, info):
    if info.file_size > MAX_MEMBER_BYTES:
        raise ValueError(f"anggota ZIP terlalu besar: {info.filename}")
    if not safe_member_name(info.filename):
        raise ValueError(f"path ZIP tidak aman: {info.filename}")
    return archive.read(info)


def qname(namespace, local):
    return f"{{{namespace}}}{local}" if namespace else local


def resolve_archive_reference(href, source_name, archive_names):
    """Resolve a relative package/schema reference to an exact ZIP member."""
    if not href:
        return None
    parsed = urlsplit(href)
    if parsed.scheme or parsed.netloc or parsed.query or parsed.fragment:
        return None
    relative = unquote(parsed.path)
    if not relative:
        return None
    candidate = posixpath.normpath(posixpath.join(posixpath.dirname(source_name), relative))
    if candidate.startswith("/") or candidate == ".." or candidate.startswith("../"):
        return None
    return candidate if candidate in archive_names else None


def resolve_href(href, source_name, schema_ids, archive_names):
    """Resolve only local archive members; never follow external or escaping URIs."""
    if not href:
        return None
    parsed = urlsplit(href)
    if parsed.scheme or parsed.netloc or parsed.query or not parsed.fragment:
        return None
    if parsed.path:
        candidate = resolve_archive_reference(parsed.path, source_name, archive_names)
    else:
        candidate = source_name if source_name in archive_names else None
    if not candidate:
        return None
    return schema_ids.get(f"{candidate}#{parsed.fragment}")


def namespace_prefixes(raw):
    """Read namespace declarations in the document root scope for QName-valued attributes."""
    prefixes = {}
    try:
        iterator = SafeET.iterparse(io.BytesIO(raw), events=("start-ns", "start"))
        for event, value in iterator:
            if event == "start-ns":
                prefix, uri = value
                prefixes.setdefault(prefix or "", uri)
            else:
                break
    except Exception:
        return {}
    return prefixes


def resolve_lexical_qname(value, prefixes):
    if not value:
        return None
    value = value.strip()
    if value.startswith("{") and "}" in value:
        return value
    if ":" in value:
        prefix, local = value.split(":", 1)
        namespace = prefixes.get(prefix)
        return f"{{{namespace}}}{local}" if namespace else None
    namespace = prefixes.get("")
    return f"{{{namespace}}}{value}" if namespace else value


def local_text(root, local_name):
    for node in root.iter():
        if node.tag.rsplit("}", 1)[-1] == local_name:
            value = "".join(node.itertext()).strip()
            if value:
                return value
    return None


def parse_taxonomy_package(archive, infos):
    names = {item.filename for item in infos}
    candidates = [
        name for name in sorted(names)
        if PurePosixPath(name).name.lower() == "taxonomypackage.xml"
    ]
    if not candidates:
        return {"present": False, "entry_points": []}
    name = candidates[0]
    root = SafeET.fromstring(archive.read(archive.getinfo(name)))
    package = {
        "present": True,
        "file": name,
        "name": local_text(root, "name"),
        "description": local_text(root, "description"),
        "version": local_text(root, "version"),
        "publisher": local_text(root, "publisher"),
        "publisher_url": local_text(root, "publisherURL"),
        "publication_date": local_text(root, "publicationDate"),
        "entry_points": [],
    }
    for node in root.iter():
        if node.tag.rsplit("}", 1)[-1] != "entryPoint":
            continue
        entry = {
            "name": None,
            "description": None,
            "documents": [],
        }
        for child in node.iter():
            local = child.tag.rsplit("}", 1)[-1]
            if local in ("name", "description") and not entry[local]:
                entry[local] = "".join(child.itertext()).strip() or None
            elif local == "entryPointDocument":
                href = child.attrib.get(f"{XLINK}href")
                if href:
                    entry["documents"].append(href)
        if entry["documents"]:
            resolved = []
            for href in entry["documents"]:
                member = resolve_archive_reference(href, name, names)
                resolved.append({
                    "href": href,
                    "archive_member": member,
                    "exists_in_archive": member is not None,
                    "is_schema": bool(member and member.lower().endswith(".xsd")),
                })
            entry["resolved_documents"] = resolved
            package["entry_points"].append(entry)
    return package


def parse_schema(name, root, raw, archive_names):
    target_ns = root.attrib.get("targetNamespace", "")
    prefixes = namespace_prefixes(raw)
    concepts = []
    ids = {}
    for node in root.findall(f"{XS}element"):
        local = node.attrib.get("name")
        if not local:
            continue
        concept = {
            "qname": qname(target_ns, local),
            "namespace_uri": target_ns,
            "local_name": local,
            "schema_file": name,
            "schema_id": node.attrib.get("id"),
            "type": node.attrib.get("type"),
            "type_qname": resolve_lexical_qname(node.attrib.get("type"), prefixes),
            "substitution_group": node.attrib.get("substitutionGroup"),
            "substitution_group_qname": resolve_lexical_qname(node.attrib.get("substitutionGroup"), prefixes),
            "abstract": node.attrib.get("abstract", "false").lower() == "true",
            "nillable": node.attrib.get("nillable", "false").lower() == "true",
            "period_type": None,
            "balance": None,
            "typed_domain_ref": node.attrib.get(f"{XBRLDT}typedDomainRef"),
            "typed_domain_qname": None,
            "concept_kind": (
                "dimension" if resolve_lexical_qname(node.attrib.get("substitutionGroup"), prefixes) == f"{XBRLDT}dimensionItem"
                else "hypercube" if resolve_lexical_qname(node.attrib.get("substitutionGroup"), prefixes) == f"{XBRLDT}hypercubeItem"
                else "domain" if resolve_lexical_qname(node.attrib.get("substitutionGroup"), prefixes) == f"{XBRLDT}domainItem"
                else "ordinary"
            ),
        }
        for annotation in node.findall(f"{XS}annotation/{XS}appinfo/*"):
            kind = annotation.tag
            if kind == f"{XBRLI}periodType":
                concept["period_type"] = (annotation.text or "").strip() or annotation.attrib.get("periodType")
            elif kind == f"{XBRLI}balance":
                concept["balance"] = (annotation.text or "").strip() or annotation.attrib.get("balance")
        concepts.append(concept)
        if concept["schema_id"]:
            ids[f"{name}#{concept['schema_id']}"] = concept["qname"]
    return target_ns, concepts, ids


def parse_linkbase(name, root, schema_ids, archive_names, labels, relationships):
    for link in root.iter():
        if link.tag not in (f"{LINK}labelLink", f"{LINK}presentationLink",
                            f"{LINK}calculationLink", f"{LINK}definitionLink"):
            continue
        locators = {}
        resources = {}
        for child in list(link):
            if child.tag == f"{LINK}loc":
                locators[child.attrib.get(f"{XLINK}label")] = resolve_href(
                    child.attrib.get(f"{XLINK}href"), name, schema_ids, archive_names
                )
            elif child.tag == f"{LINK}label":
                resources[child.attrib.get(f"{XLINK}label")] = {
                    "text": "".join(child.itertext()).strip(),
                    "language": child.attrib.get(XML_LANG),
                    "role": child.attrib.get(f"{XLINK}role"),
                }
        for child in list(link):
            if child.tag == f"{LINK}labelArc":
                concept = locators.get(child.attrib.get(f"{XLINK}from"))
                label = resources.get(child.attrib.get(f"{XLINK}to"))
                if concept and label and label["text"]:
                    labels[concept].append({
                        **label,
                        "linkbase_file": name,
                        "link_role": link.attrib.get(f"{XLINK}role"),
                    })
            elif child.tag in (f"{LINK}presentationArc", f"{LINK}calculationArc",
                               f"{LINK}definitionArc"):
                source = locators.get(child.attrib.get(f"{XLINK}from"))
                target = locators.get(child.attrib.get(f"{XLINK}to"))
                if source and target:
                    relationships.append({
                        "kind": child.tag.rsplit("}", 1)[-1].replace("Arc", ""),
                        "source": source,
                        "target": target,
                        "link_role": link.attrib.get(f"{XLINK}role"),
                        "arcrole": child.attrib.get(f"{XLINK}arcrole"),
                        "order": child.attrib.get("order"),
                        "weight": child.attrib.get("weight"),
                        "preferred_label": child.attrib.get("preferredLabel"),
                        "context_element": child.attrib.get(f"{XBRLDT}contextElement"),
                        "target_role": child.attrib.get(f"{XBRLDT}targetRole"),
                        "closed": child.attrib.get(f"{XBRLDT}closed"),
                        "usable": child.attrib.get(f"{XBRLDT}usable"),
                        "linkbase_file": name,
                        "arc_attributes": {
                            key: value for key, value in child.attrib.items()
                            if key not in (f"{XLINK}from", f"{XLINK}to", f"{XLINK}arcrole")
                        },
                    })



def parse_instance_contexts(name, root, prefixes=None):
    """Extract context identity and dimensional metadata without interpreting facts."""
    prefixes = prefixes or {}
    contexts = []
    for node in root.iter(f"{XBRLI}context"):
        entity = node.find(f"{XBRLI}entity")
        identifier = entity.find(f"{XBRLI}identifier") if entity is not None else None
        period = node.find(f"{XBRLI}period")
        period_data = {}
        if period is not None:
            for tag in ("instant", "startDate", "endDate", "forever"):
                child = period.find(f"{XBRLI}{tag}")
                if child is not None:
                    period_data[tag] = (child.text or "").strip() or True
        dimensions = []
        for container_name in ("segment", "scenario"):
            container = entity.find(f"{XBRLI}{container_name}") if container_name == "segment" and entity is not None else node.find(f"{XBRLI}{container_name}")
            if container is None:
                continue
            for member in list(container):
                local = member.tag.rsplit("}", 1)[-1]
                if local == "explicitMember":
                    dimensions.append({
                        "kind": "explicit",
                        "container": container_name,
                        "dimension": member.attrib.get("dimension"),
                        "member": (member.text or "").strip(),
                    })
                elif local == "typedMember":
                    dimensions.append({
                        "kind": "typed",
                        "container": container_name,
                        "dimension": member.attrib.get("dimension"),
                        "typed_member_xml": SafeET.tostring(member, encoding="unicode"),
                    })
        contexts.append({
            "context_id": node.attrib.get("id"),
            "entity_scheme": identifier.attrib.get("scheme") if identifier is not None else None,
            "entity_identifier": (identifier.text or "").strip() if identifier is not None else None,
            "period": period_data,
            "dimensions": dimensions,
            "segment_present": entity is not None and entity.find(f"{XBRLI}segment") is not None,
            "scenario_present": node.find(f"{XBRLI}scenario") is not None,
            "source_file": name,
        })
    return contexts


def build_relationship_sets(relationships):
    grouped = defaultdict(list)
    for relation in relationships:
        key = (
            relation.get("kind"),
            relation.get("link_role"),
            relation.get("arcrole"),
        )
        grouped[key].append(relation)
    result = []
    for (kind, role, arcrole), arcs in sorted(
        grouped.items(), key=lambda item: tuple(value or "" for value in item[0])
    ):
        result.append({
            "kind": kind,
            "link_role": role,
            "arcrole": arcrole,
            "arc_count": len(arcs),
            "arcs": sorted(
                arcs,
                key=lambda item: (
                    item.get("source") or "",
                    item.get("order") or "",
                    item.get("target") or "",
                ),
            ),
        })
    return result



def build_dimension_relationships(relationships, concepts):
    """Classify standard XBRL Dimensions arcs without inferring applicability."""
    known = {item["qname"]: item for item in concepts}
    arcrole_suffixes = {
        "all": "hypercube_all",
        "notAll": "hypercube_not_all",
        "hypercube-dimension": "hypercube_dimension",
        "dimension-domain": "dimension_domain",
        "domain-member": "domain_member",
        "dimension-default": "dimension_default",
    }
    result = []
    for relation in relationships:
        arcrole = relation.get("arcrole") or ""
        suffix = arcrole.rsplit("/", 1)[-1]
        if "xbrl.org/int/dim/arcrole/" not in arcrole or suffix not in arcrole_suffixes:
            continue
        source = relation.get("source")
        target = relation.get("target")
        result.append({
            "relation_type": arcrole_suffixes[suffix],
            "arcrole": arcrole,
            "link_role": relation.get("link_role"),
            "source_qname": source,
            "source_kind": known.get(source, {}).get("concept_kind", "unresolved"),
            "target_qname": target,
            "target_kind": known.get(target, {}).get("concept_kind", "unresolved"),
            "target_role": relation.get("target_role"),
            "context_element": relation.get("context_element"),
            "closed": relation.get("closed"),
            "usable": relation.get("usable"),
            "order": relation.get("order"),
            "priority": relation.get("arc_attributes", {}).get("priority"),
            "use": relation.get("arc_attributes", {}).get("use"),
            "source_resolved": source in known,
            "target_resolved": target in known,
        })
    return sorted(
        result,
        key=lambda item: (
            item.get("link_role") or "",
            item["relation_type"],
            item.get("source_qname") or "",
            item.get("order") or "",
            item.get("target_qname") or "",
        ),
    )



def effective_dimension_arcs(relationships):
    """Apply priority/prohibition to equivalent standard dimension arcs."""
    grouped = defaultdict(list)
    for relation in relationships:
        arcrole = relation.get("arcrole") or ""
        if "xbrl.org/int/dim/arcrole/" not in arcrole:
            continue
        key = (
            relation.get("link_role"),
            arcrole,
            relation.get("source"),
            relation.get("target"),
        )
        grouped[key].append(relation)

    effective = []
    suppressed = []
    for key, arcs in sorted(grouped.items(), key=lambda item: tuple(value or "" for value in item[0])):
        def priority(arc):
            raw = arc.get("arc_attributes", {}).get("priority", "0")
            try:
                return int(raw)
            except (TypeError, ValueError):
                return 0

        highest = max(priority(arc) for arc in arcs)
        top = [arc for arc in arcs if priority(arc) == highest]
        if any(arc.get("arc_attributes", {}).get("use") == "prohibited" for arc in top):
            suppressed.extend(arcs)
            continue
        effective.extend(arc for arc in top if arc.get("arc_attributes", {}).get("use") != "prohibited")
        suppressed.extend(arc for arc in arcs if arc not in top)

    return effective, suppressed


def build_dimension_network(relationships, concepts, max_paths=10000, max_depth=64):
    """Build bounded dimensional relationship paths; does not validate contexts."""
    known = {item["qname"]: item for item in concepts}
    classified = build_dimension_relationships(relationships, concepts)
    effective, suppressed = effective_dimension_arcs(relationships)

    by_role_source = defaultdict(list)
    for arc in effective:
        arcrole = arc.get("arcrole") or ""
        suffix = arcrole.rsplit("/", 1)[-1]
        if suffix in ("hypercube-dimension", "dimension-domain", "domain-member"):
            by_role_source[(arc.get("link_role"), arc.get("source"))].append(arc)

    paths = []
    truncated = False
    starts = [
        arc for arc in effective
        if (arc.get("arcrole") or "").rsplit("/", 1)[-1] in ("all", "notAll")
    ]
    for start in starts:
        relation_type = (start.get("arcrole") or "").rsplit("/", 1)[-1]
        stack = [{
            "node": start.get("target"),
            "role": start.get("target_role") or start.get("link_role"),
            "chain": [{
                "relation_type": relation_type,
                "source": start.get("source"),
                "target": start.get("target"),
                "link_role": start.get("link_role"),
                "target_role": start.get("target_role"),
                "context_element": start.get("context_element"),
                "closed": start.get("closed"),
            }],
            "visited": frozenset({(start.get("link_role"), start.get("source"), start.get("target"), relation_type)}),
        }]
        while stack:
            state = stack.pop()
            if len(state["chain"]) >= max_depth:
                continue
            next_arcs = by_role_source.get((state["role"], state["node"]), [])
            for arc in next_arcs:
                suffix = (arc.get("arcrole") or "").rsplit("/", 1)[-1]
                marker = (arc.get("link_role"), arc.get("source"), arc.get("target"), suffix)
                if marker in state["visited"]:
                    continue
                chain = state["chain"] + [{
                    "relation_type": suffix,
                    "source": arc.get("source"),
                    "target": arc.get("target"),
                    "link_role": arc.get("link_role"),
                    "target_role": arc.get("target_role"),
                    "usable": arc.get("usable"),
                }]
                if suffix == "hypercube-dimension":
                    paths.append({
                        "path_type": "hypercube_dimension",
                        "primary_item": start.get("source"),
                        "hypercube": start.get("target"),
                        "arc_type": relation_type,
                        "link_role": start.get("link_role"),
                        "context_element": start.get("context_element"),
                        "closed": start.get("closed"),
                        "dimension": arc.get("target"),
                        "dimension_kind": known.get(arc.get("target"), {}).get("concept_kind", "unresolved"),
                        "relationship_chain": chain,
                    })
                    if len(paths) >= max_paths:
                        truncated = True
                        stack.clear()
                        break
                elif suffix == "domain-member":
                    dimension = next(
                        (item.get("target") for item in chain if item.get("relation_type") == "hypercube-dimension"),
                        None,
                    )
                    paths.append({
                        "path_type": "dimension_member",
                        "primary_item": start.get("source"),
                        "hypercube": start.get("target"),
                        "arc_type": relation_type,
                        "link_role": start.get("link_role"),
                        "dimension": dimension,
                        "domain": next(
                            (item.get("target") for item in chain if item.get("relation_type") == "dimension-domain"),
                            None,
                        ),
                        "member": arc.get("target"),
                        "member_usable": arc.get("usable"),
                        "relationship_chain": chain,
                    })
                    if len(paths) >= max_paths:
                        truncated = True
                        stack.clear()
                        break
                stack.append({
                    "node": arc.get("target"),
                    "role": arc.get("target_role") or arc.get("link_role"),
                    "chain": chain,
                    "visited": state["visited"] | {marker},
                })
            if truncated:
                break
        if truncated:
            break

    hypercube_bindings = []
    for arc in starts:
        suffix = (arc.get("arcrole") or "").rsplit("/", 1)[-1]
        hypercube_bindings.append({
            "primary_item": arc.get("source"),
            "hypercube": arc.get("target"),
            "arc_type": suffix,
            "link_role": arc.get("link_role"),
            "context_element": arc.get("context_element"),
            "closed": arc.get("closed"),
            "target_role": arc.get("target_role"),
            "effective": True,
        })
    effective_dimension_defaults = [
        {
            "link_role": arc.get("link_role"),
            "dimension": arc.get("source"),
            "member": arc.get("target"),
        }
        for arc in effective
        if (arc.get("arcrole") or "").rsplit("/", 1)[-1] == "dimension-default"
    ]

    return {
        "effective_arc_count": len(effective),
        "suppressed_arc_count": len(suppressed),
        "hypercube_binding_count": len(hypercube_bindings),
        "hypercube_bindings": hypercube_bindings,
        "effective_dimension_defaults": effective_dimension_defaults,
        "dimension_path_count": len(paths),
        "dimension_paths_truncated": truncated,
        "dimension_paths": paths,
        "classification_count": len(classified),
        "note": "Traversal terbatas mengikuti targetRole; bukan validasi XBRL Dimensions penuh atau evaluasi context.",
    }



def validate_instance_context_dimensions(contexts, concepts, relationships, dimension_network):
    """Run structural dimension checks; fact-specific hypercube applicability is deferred."""
    concept_by_qname = {item["qname"]: item for item in concepts}
    dimension_paths = dimension_network.get("dimension_paths", [])
    dimensions_by_hypercube = defaultdict(set)
    members_by_dimension = defaultdict(set)
    for path in dimension_paths:
        if path.get("path_type") == "hypercube_dimension":
            dimensions_by_hypercube[path.get("hypercube")].add(path.get("dimension"))
        elif path.get("path_type") == "dimension_member":
            members_by_dimension[path.get("dimension")].add(path.get("member"))

    defaults = defaultdict(set)
    for relation in relationships:
        if (relation.get("arcrole") or "").rsplit("/", 1)[-1] == "dimension-default":
            defaults[relation.get("source")].add(relation.get("target"))

    results = []
    for context in contexts:
        issues = []
        seen = set()
        explicit = {}
        for dimension in context.get("dimensions", []):
            dimension_qname = dimension.get("dimension")
            if not dimension_qname:
                issues.append({"code": "dimension_qname_unresolved", "severity": "unknown"})
                continue
            if dimension_qname in seen:
                issues.append({"code": "duplicate_dimension", "severity": "error", "dimension": dimension_qname})
            seen.add(dimension_qname)
            concept = concept_by_qname.get(dimension_qname)
            if not concept:
                issues.append({"code": "dimension_concept_unresolved", "severity": "unknown", "dimension": dimension_qname})
                continue
            if concept.get("concept_kind") != "dimension":
                issues.append({"code": "concept_not_dimension", "severity": "error", "dimension": dimension_qname})
            if dimension.get("kind") == "explicit":
                member = dimension.get("member")
                explicit[dimension_qname] = member
                if not member:
                    issues.append({"code": "explicit_member_qname_unresolved", "severity": "unknown", "dimension": dimension_qname})
                elif member not in concept_by_qname:
                    issues.append({"code": "explicit_member_concept_unresolved", "severity": "unknown", "dimension": dimension_qname, "member": member})
                elif not members_by_dimension.get(dimension_qname):
                    issues.append({"code": "dimension_member_network_unavailable", "severity": "unknown", "dimension": dimension_qname})
                elif member not in members_by_dimension[dimension_qname]:
                    issues.append({"code": "member_not_found_in_dimension_network", "severity": "error", "dimension": dimension_qname, "member": member})
                if member in defaults.get(dimension_qname, set()):
                    issues.append({"code": "explicit_member_equals_default", "severity": "error", "dimension": dimension_qname, "member": member})
            elif dimension.get("kind") == "typed":
                typed_domain = concept.get("typed_domain_qname")
                member_root = dimension.get("typed_member_root_qname")
                if not typed_domain:
                    issues.append({"code": "typed_domain_unresolved", "severity": "unknown", "dimension": dimension_qname})
                elif not member_root:
                    issues.append({"code": "typed_member_content_missing", "severity": "error", "dimension": dimension_qname})
                elif member_root != typed_domain:
                    issues.append({"code": "typed_member_root_mismatch", "severity": "error", "dimension": dimension_qname, "expected": typed_domain, "actual": member_root})

        status = "invalid" if any(item["severity"] == "error" for item in issues) else (
            "needs_review" if issues else "structurally_unchecked"
        )
        results.append({
            "context_id": context.get("context_id"),
            "entity_identifier": context.get("entity_identifier"),
            "period": context.get("period"),
            "dimension_count": len(context.get("dimensions", [])),
            "explicit_dimensions": explicit,
            "status": status,
            "issues": issues,
            "applicability_status": "not_checked_without_fact_primary_item",
        })
    return {
        "context_count": len(results),
        "invalid_count": sum(item["status"] == "invalid" for item in results),
        "needs_review_count": sum(item["status"] == "needs_review" for item in results),
        "structurally_unchecked_count": sum(item["status"] == "structurally_unchecked" for item in results),
        "contexts": results,
        "note": "Pemeriksaan struktural awal; tidak membuktikan applicability hypercube tanpa konsep fakta, dan bukan validasi XBRL penuh.",
    }



def build_catalog(path):
    size = path.stat().st_size
    if size <= 0 or size > MAX_ARCHIVE_BYTES:
        raise ValueError(f"ukuran ZIP harus 1 byte sampai {MAX_ARCHIVE_BYTES} byte")
    archive_hash = sha256_file(path)
    with zipfile.ZipFile(path) as archive:
        infos = [item for item in archive.infolist() if not item.is_dir()]
        if len(infos) > MAX_MEMBERS:
            raise ValueError("jumlah anggota ZIP melebihi batas")
        total = sum(item.file_size for item in infos)
        if total > MAX_TOTAL_UNCOMPRESSED:
            raise ValueError("total ukuran hasil dekompresi ZIP melebihi batas")
        for item in infos:
            if not safe_member_name(item.filename):
                raise ValueError(f"path ZIP tidak aman: {item.filename}")
            if item.file_size > MAX_MEMBER_BYTES:
                raise ValueError(f"anggota ZIP terlalu besar: {item.filename}")
        archive_names = {item.filename for item in infos}
        taxonomy_package = parse_taxonomy_package(archive, infos)
        schemas = {}
        schema_ids = {}
        concepts = []
        taxonomy_namespaces = set()
        schema_names = {item.filename for item in infos if item.filename.lower().endswith(".xsd")}
        linkbase_names = {item.filename for item in infos if item.filename.lower().endswith((".xml", ".xbrl")) and item.filename not in schema_names}
        for name in sorted(schema_names):
            raw = read_member(archive, archive.getinfo(name))
            root = SafeET.fromstring(raw)
            if root.tag != f"{XS}schema":
                continue
            namespace, found, ids = parse_schema(name, root, raw, archive_names)
            schemas[name] = {"target_namespace": namespace}
            if namespace:
                taxonomy_namespaces.add(namespace)
            concepts.extend(found)
            schema_ids.update(ids)
            for child in root:
                if child.tag in (f"{XS}import", f"{XS}include", f"{XS}redefine"):
                    schemas[name].setdefault("references", []).append({
                        "kind": child.tag.rsplit("}", 1)[-1],
                        "namespace": child.attrib.get("namespace"),
                        "schema_location": child.attrib.get("schemaLocation"),
                        "resolved_schema_location": resolve_archive_reference(
                            child.attrib.get("schemaLocation"), name, archive_names
                        ),
                    })
        # Resolve typedDomainRef only after all schemas have populated the full archive-path ID index.
        for concept in concepts:
            if concept.get("typed_domain_ref"):
                concept["typed_domain_qname"] = resolve_href(
                    concept["typed_domain_ref"], concept["schema_file"], schema_ids, archive_names
                )
        if len(concepts) > MAX_CONCEPTS:
            raise ValueError("jumlah konsep melebihi batas")
        labels = defaultdict(list)
        relationships = []
        instance_contexts = []
        for name in sorted(linkbase_names):
            raw = read_member(archive, archive.getinfo(name))
            if not raw.lstrip().startswith(b"<"):
                continue
            try:
                root = SafeET.fromstring(raw)
            except Exception:
                # Bukan XML taxonomy/linkbase; lewati tanpa mengeksekusi atau mengambil referensi eksternal.
                continue
            parse_linkbase(name, root, schema_ids, archive_names, labels, relationships)
            if root.tag == f"{XBRLI}xbrl":
                instance_contexts.extend(parse_instance_contexts(name, root, namespace_prefixes(raw)))
                if len(instance_contexts) > 100_000:
                    raise ValueError("jumlah context instance melebihi batas")

        for concept in concepts:
            concept["labels"] = sorted(
                labels.get(concept["qname"], []),
                key=lambda item: (item.get("language") or "", item.get("role") or "", item["text"]),
            )
        entry_points = []
        for name in sorted(infos, key=lambda item: item.filename):
            if name.filename.lower().endswith((".xsd", ".xml")) and (
                "entry" in name.filename.lower() or "ep-" in name.filename.lower()
            ):
                entry_points.append(name.filename)
        return {
            "archive": {
                "file_name": path.name,
                "file_size": size,
                "sha256": archive_hash,
                "member_count": len(infos),
                "taxonomy_schema_count": len(schemas),
                "linkbase_file_count": len(linkbase_names),
            },
            "catalog_status": "taxonomy_catalog_unreviewed",
            "network_access": False,
            "archive_extraction": False,
            "schemas": schemas,
            "taxonomy_package": taxonomy_package,
            "entry_point_candidates": entry_points,
            "namespaces": sorted(taxonomy_namespaces),
            "concept_count": len(concepts),
            "concepts": sorted(concepts, key=lambda item: item["qname"]),
            "relationship_count": len(relationships),
            "relationships": relationships,
            "relationship_sets": build_relationship_sets(relationships),
            "dimension_relationship_count": len(build_dimension_relationships(relationships, concepts)),
            "dimension_relationships": build_dimension_relationships(relationships, concepts),
            "dimension_network": build_dimension_network(relationships, concepts),
            "instance_context_count": len(instance_contexts),
            "instance_contexts": instance_contexts,
            "context_dimension_validation": validate_instance_context_dimensions(
                instance_contexts, concepts, relationships, build_dimension_network(relationships, concepts)
            ),
            "mapping": {
                "status": "not_applied",
                "note": "Katalog taxonomy bukan mapping metrik fundamental yang disetujui.",
            },
        }


def main():
    parser = argparse.ArgumentParser(
        description="Baca katalog schema/linkbase XBRL dari ZIP taxonomy lokal; tanpa ekstraksi atau jaringan."
    )
    parser.add_argument("archive", type=Path, help="ZIP taxonomy resmi yang sudah diperoleh secara sah")
    parser.add_argument("--output", type=Path, required=True, help="Path JSON katalog")
    args = parser.parse_args()
    try:
        result = build_catalog(args.archive)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, zipfile.BadZipFile, RuntimeError) as exc:
        raise SystemExit(str(exc)) from None
    print(
        f"Katalog selesai: {result['concept_count']} konsep, "
        f"{result['relationship_count']} relasi, output={args.output}"
    )
    print("READ ONLY: tidak ada ekstraksi ZIP, request jaringan, atau perubahan database.")
    print("STATUS: taxonomy_catalog_unreviewed; mapping metrik tidak diterapkan.")


if __name__ == "__main__":
    main()
