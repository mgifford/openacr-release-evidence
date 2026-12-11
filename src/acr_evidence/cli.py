"""Command line interface for release-scoped accessibility evidence.

No command produces a conformance decision. ``collect`` gathers evidence,
``analyze`` applies documented applicability rules, and ``report`` renders an
accessible draft artifact for human review.
"""
import argparse
import json
import os
from pathlib import Path

from .build import build
from .collect import collect_issues
from .git_release import commit_in_ref
from .atag import load_scope, render_atag_report
from .openacr import export_worksheet
from .openacr_export import OpenACRError, export_openacr, validate_file
from .weekly_summary import generate_weekly
from .criterion_summaries import summarize_collection
from .acr_narrative import render_acr_narrative
from .release import analyze_collection
from .inventory import build_inventory, compare_inventories, write_json
from .lineage import load_lineage
from .provenance_report import build_artifact, write_target_artifacts
from .report import render_landing, render_report
from .adapters.drupal import fetch_issues as fetch_drupal
from .adapters.drupal import find_issues as find_drupal_issues
from .release_ledger import collect_and_build_ledger
from .adapters.drupalorg_cli import collect_issue, collect_releases, save_private_snapshot
from .adapters.core_lab import build_import, load_manifest, targets_from_config
from .claim_validation import validate_claims_citations
from .criterion_claims import build_claims_report, load_claims_document
from .evidence import load_evidence_records
from .publication import check_publication_readiness
from .review_packet import build_packet, load_packet_inputs, packet_digest, write_packet


def load_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def save_json(path, obj):
    dest = Path(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _split_ids(value):
    if not value:
        return []
    return [item.strip() for item in value.split(",") if item.strip()]


def _split_ints(value):
    if not value:
        return None
    return [int(item) for item in _split_ids(value)]


def _query_from_args(args, manifest):
    """Let a target manifest carry its reproducible collection configuration."""
    config = manifest.get("collection") or {}

    def pick(value, key, default=None):
        return value if value not in (None, "") else config.get(key, default)

    return {
        "project": pick(args.project, "project", "drupal"),
        "project_id": pick(args.project_id, "project_id"),
        "tag": pick(args.tag, "tag", "Accessibility"),
        "tag_tid": str(pick(args.tag_tid, "tag_tid", "1101")),
        "max_issues": int(pick(args.max_issues, "max_issues", 20)),
        "include_ids": _split_ids(args.ids) if args.ids else list(config.get("include_ids") or []),
        "statuses": _split_ints(args.statuses) if args.statuses else config.get("statuses"),
        "detail_limit": int(pick(getattr(args, "detail_limit", None), "detail_limit", 60)),
        "detail_ids": _split_ids(getattr(args, "detail_ids", None)) if getattr(args, "detail_ids", None) else list(config.get("detail_ids") or []),
        "component": pick(args.component, "component"),
        "since": pick(args.since, "since"),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Release-scoped accessibility evidence, never an automated ACR"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    b = sub.add_parser("build", help="Generate draft evidence and static website from normalized legacy input")
    b.add_argument("--manifest", required=True)
    b.add_argument("--issues", required=True)
    b.add_argument("--output", default="site")

    for cmd in ("fetch-drupal",):
        x = sub.add_parser(cmd, help="Retrieve explicit public issue IDs (legacy REST adapter)")
        x.add_argument("--ids", required=True, help="Comma-separated numeric issue IDs")
        x.add_argument("--output", required=True)
        x.add_argument("--project", required=True)

    c = sub.add_parser("collect-drupal", help="Archive one Drupal.org/GitLab issue and all MR states through drupalorg-cli")
    c.add_argument("--issue", required=True, help="Issue NID or project-scoped GitLab work item reference")
    c.add_argument("--output", required=True, help="Private snapshot filename; must not exist")
    c.add_argument("--no-mrs", action="store_true")

    r = sub.add_parser("drupal-releases", help="Read release listing via drupalorg-cli")
    r.add_argument("--project", required=True)
    r.add_argument("--output", required=True)

    g = sub.add_parser("git-check", help="Check a commit is contained in a local git ref")
    g.add_argument("--repo", required=True)
    g.add_argument("--commit", required=True)
    g.add_argument("--ref", required=True)

    e = sub.add_parser("export-draft", help="Export INCOMPLETE YAML review worksheet, not OpenACR")
    e.add_argument("--evidence", required=True)
    e.add_argument("--output", required=True)

    col = sub.add_parser("collect", help="Collect and normalize Drupal issues with provenance and caching")
    col.add_argument("--manifest", required=True)
    col.add_argument("--project", default=None)
    col.add_argument("--project-id", default=None, help="Drupal.org project node ID (drupal core is 3060)")
    col.add_argument("--tag", default=None, help="Human-readable tag name for the collection record")
    col.add_argument("--tag-tid", default=None, help="Drupal.org taxonomy term ID (Accessibility is 1101)")
    col.add_argument("--max", type=int, default=None, dest="max_issues")
    col.add_argument("--ids", default=None, help="Comma-separated explicit Drupal NIDs for a reproducible sample")
    col.add_argument("--statuses", default=None, help="Comma-separated numeric Drupal status codes")
    col.add_argument("--detail-limit", default=None, help="Number of review-priority issues to fetch with full comments/MRs")
    col.add_argument("--detail-ids", default=None, help="Comma-separated issue IDs to fetch with full evidence")
    col.add_argument("--component", default=None)
    col.add_argument("--since", default=None, help="Only include issues changed since this ISO timestamp")
    col.add_argument("--output", required=True)
    col.add_argument("--previous-collection", default=None, help="Committed normalized collection to reuse for unchanged issues")
    col.add_argument("--raw-dir", default="private-evidence/raw")
    col.add_argument("--cache-dir", default=".cache/acr-evidence")
    col.add_argument("--refresh", action="store_true")

    ana = sub.add_parser("analyze", help="Classify a collection against a Drupal Core release tag")
    ana.add_argument("--collection", required=True)
    ana.add_argument("--manifest", required=True)
    ana.add_argument("--release", required=True)
    ana.add_argument("--branch", default=None)
    ana.add_argument("--branches", default=None, help="Comma-separated branches to index")
    ana.add_argument("--since", default=None)
    ana.add_argument("--output", required=True)
    ana.add_argument("--cache-dir", default=".cache/acr-evidence")
    ana.add_argument("--refresh", action="store_true")

    multi = sub.add_parser("multi", help="Analyze a shared collection against multiple declared targets")
    multi.add_argument("--collection", required=True)
    multi.add_argument("--targets", default="config/drupal-core-targets.json")
    multi.add_argument("--output", required=True)
    multi.add_argument("--cache-dir", default=".cache/acr-evidence")
    multi.add_argument("--refresh", action="store_true")

    ledger = sub.add_parser("release-ledger", help="Build the separate closed-fixed release transition ledger")
    ledger.add_argument("--project", default="drupal")
    ledger.add_argument("--project-id", default=None)
    ledger.add_argument("--tag-tid", default="1101")
    ledger.add_argument("--since", default=None)
    ledger.add_argument("--targets", default="config/drupal-core-targets.json")
    ledger.add_argument("--release-changes", default="config/release-changes.json")
    ledger.add_argument("--output", default="reports/release-ledger.json")
    ledger.add_argument("--cache-dir", default=".cache/acr-evidence")
    ledger.add_argument("--refresh", action="store_true")

    atag = sub.add_parser("atag-report", help="Render ATAG 2.0 authoring evidence and a WAI ATAG Report Tool JSON draft")
    atag.add_argument("--collection", required=True)
    atag.add_argument("--output", required=True)
    atag.add_argument("--scope", default=None, help="Optional curated ATAG Part A/B scope JSON")

    weekly = sub.add_parser("weekly-summary", help="Generate deterministic weekly facts and an optional Hugging Face executive summary")
    weekly.add_argument("--current-collection", required=True)
    weekly.add_argument("--previous-collection", default=None)
    weekly.add_argument("--context", default="context/DRUPAL.md", help="Human-authored ACR/AI context file")
    weekly.add_argument("--reports", default="reports")
    weekly.add_argument("--previous-reports", default=None)
    weekly.add_argument("--output", default="reports/weekly")
    weekly.add_argument("--provider", choices=["none", "huggingface", "cloudflare"], default="none")
    weekly.add_argument("--model", default=None)
    weekly.add_argument("--provider-name", default=None)
    weekly.add_argument("--endpoint", default=None)
    weekly.add_argument("--prompt-version", default="weekly-evidence-v1")
    weekly.add_argument("--date", default=None)

    criteria = sub.add_parser("criterion-summaries", help="Generate optional AI barrier summaries for ACR criteria")
    criteria.add_argument("--collection", required=True)
    criteria.add_argument("--output", default="reports/acr-summaries.json")
    criteria.add_argument("--provider", choices=["none", "huggingface", "cloudflare"], default="none")
    criteria.add_argument("--model", default=None)
    criteria.add_argument("--provider-name", default=None)
    criteria.add_argument("--endpoint", default=None)

    oa = sub.add_parser("openacr-export", help="Export and validate a draft OpenACR YAML skeleton")
    oa.add_argument("--analysis", required=True)
    oa.add_argument("--output", required=True)
    oa.add_argument("--catalog", default=None)
    oa.add_argument("--schema", default=None)

    ov = sub.add_parser("openacr-validate", help="Validate an edited OpenACR YAML against the official schema and catalog")
    ov.add_argument("--file", required=True)
    ov.add_argument("--catalog", default=None)
    ov.add_argument("--schema", default=None)
    ov.add_argument("--strict", action="store_true", help="Require a reviewed, non-draft document with populated adherence")

    rep = sub.add_parser("report", help="Render a static, no-JavaScript evidence report")
    rep.add_argument("--analysis", required=True)
    rep.add_argument("--collection", default=None, help="Optional full collection to restore comments/descriptions for rendering")
    rep.add_argument("--output", required=True)
    rep.add_argument("--css", default=None)

    ci = sub.add_parser("component-inventory", help="Extract a deterministic module/theme inventory from a checked-out Core tree")
    ci.add_argument("--source", required=True, help="Checked-out source tree containing core/modules, core/themes and core/profiles")
    ci.add_argument("--ref", required=True, help="Exact tag or ref represented by the checkout")
    ci.add_argument("--ref-type", default="tag", choices=("tag", "branch"))
    ci.add_argument("--commit", default=None, help="Exact commit SHA represented by the checkout")
    ci.add_argument("--profile", default="standard")
    ci.add_argument("--retrieved-at", required=True, help="ISO 8601 retrieval time recorded in the artifact")
    ci.add_argument("--output", required=True)

    cc = sub.add_parser("component-compare", help="Compare two component inventories without inferring lineage")
    cc.add_argument("--before", required=True)
    cc.add_argument("--after", required=True)
    cc.add_argument("--note", default=None)
    cc.add_argument("--output", required=True)

    lc = sub.add_parser("lineage-check", help="Validate curated component lineage records")
    lc.add_argument("--file", required=True)

    ip = sub.add_parser("issue-provenance", help="Derive component associations from merge-request changed paths")
    ip.add_argument("--collection", required=True)
    ip.add_argument("--targets", required=True)
    ip.add_argument("--output", required=True)
    ip.add_argument("--inventory-dir", default="data/component-inventory")
    ip.add_argument("--cache-dir", default=".cache/acr-evidence")
    ip.add_argument("--refresh", action="store_true")

    pipe = sub.add_parser("pipeline", help="Collect, analyze and render in one reproducible run")
    pipe.add_argument("--manifest", required=True)
    pipe.add_argument("--project", default=None)
    pipe.add_argument("--project-id", default=None)
    pipe.add_argument("--tag", default=None)
    pipe.add_argument("--tag-tid", default=None)
    pipe.add_argument("--max", type=int, default=None, dest="max_issues")
    pipe.add_argument("--ids", default=None)
    pipe.add_argument("--statuses", default=None)
    pipe.add_argument("--component", default=None)
    pipe.add_argument("--since", default=None)
    pipe.add_argument("--release", required=True)
    pipe.add_argument("--branch", default=None)
    pipe.add_argument("--branches", default=None)
    pipe.add_argument("--output", required=True)
    pipe.add_argument("--raw-dir", default="private-evidence/raw")
    pipe.add_argument("--cache-dir", default=".cache/acr-evidence")
    pipe.add_argument("--refresh", action="store_true")

    rp = sub.add_parser("review-packet", help="Write a human review request for recorded claims; never records a decision")
    rp.add_argument("--analysis", required=True)
    rp.add_argument("--claims", default=None)
    rp.add_argument("--evidence", action="append", default=None)
    rp.add_argument("--output", required=True)

    ei = sub.add_parser("evidence-import", help="Import one validated Core Lab executed-evidence artifact and resolve target compatibility")
    ei.add_argument("--input", required=True, help="Curated Core Lab import manifest")
    ei.add_argument("--targets", default="config/drupal-core-targets.json")
    ei.add_argument("--source-root", default=None, help="Optional Core Lab checkout for offline digest verification")
    ei.add_argument("--output", required=True)

    ec = sub.add_parser("evidence-check", help="Validate claim citations, numeric derivations and review freshness")
    ec.add_argument("--analysis", required=True)
    ec.add_argument("--claims", default=None, help="Claims document; defaults to data/criterion-claims/<target>.json")
    ec.add_argument("--evidence", action="append", default=None, help="Imported evidence artifact; repeatable")
    ec.add_argument("--output", default=None)

    pc = sub.add_parser("publication-check", help="Check governance readiness of a report; never certifies conformance")
    pc.add_argument("--report-dir", required=True)
    pc.add_argument("--claims", default=None)
    pc.add_argument("--approval", default=None)
    pc.add_argument("--require-independent", action="store_true")
    pc.add_argument("--output", default=None)

    args = parser.parse_args(argv)

    if args.command == "build":
        result = build(load_json(args.manifest), load_json(args.issues), args.output)
        print(f"Wrote {len(result['findings'])} draft evidence findings to {args.output}/")
    elif args.command == "fetch-drupal":
        ids = _split_ids(args.ids)
        if not ids or len(ids) > 100:
            parser.error("Supply between 1 and 100 explicit IDs")
        items = fetch_drupal(args.project, ids)
        save_json(args.output, items)
        print(f"Saved {len(items)} issue records to {args.output}")
    elif args.command == "collect-drupal":
        result = collect_issue(args.issue, include_mrs=not args.no_mrs)
        save_private_snapshot(args.output, result)
        print(f"Saved unreviewed Drupal/GitLab CLI snapshot to {args.output}")
    elif args.command == "drupal-releases":
        result = collect_releases(args.project)
        save_private_snapshot(args.output, result)
        print(f"Saved unreviewed release listing to {args.output}")
    elif args.command == "git-check":
        print(json.dumps(commit_in_ref(args.repo, args.commit, args.ref), indent=2))
    elif args.command == "export-draft":
        export_worksheet(load_json(args.evidence), args.output)
        print(f"Wrote incomplete authoring worksheet to {args.output}; NOT a validated OpenACR")
    elif args.command == "collect":
        manifest = load_json(args.manifest)
        query = _query_from_args(args, manifest)
        artifact = collect_issues(
            manifest, query, args.output,
            raw_dir=args.raw_dir, cache_dir=args.cache_dir, refresh=args.refresh,
            previous_collection=args.previous_collection,
        )
        summary = artifact["summary"]
        print(
            f"Collected {summary['collected']} of {summary['requested']} issues "
            f"({summary.get('cached', 0)} CLI cached, {summary.get('reused', 0)} reused from the committed collection, "
            f"{summary['fetched']} fetched, {summary['failed']} failed) to {args.output}"
        )
    elif args.command == "analyze":
        collection = load_json(args.collection)
        manifest = load_json(args.manifest)
        branches = _split_ids(args.branches) if args.branches else None
        artifact = analyze_collection(
            collection, manifest, args.release,
            branch=args.branch, branches=branches, since=args.since,
            output=args.output, cache_dir=args.cache_dir, refresh=args.refresh,
        )
        summary = artifact["summary"]
        print(
            f"Analyzed {summary['findings']} findings against {args.release}; "
            f"{summary['fix_included_in_release']} fix commits in the release tag. Wrote {args.output}"
        )
    elif args.command == "multi":
        collection = load_json(args.collection)
        targets = load_json(args.targets)
        output = Path(args.output)
        analyses = []
        tag_cache = {}
        branch_cache = {}
        for target in targets.get("targets") or []:
            manifest = load_json(target["manifest"])
            target_dir = output / target["id"]
            artifact = analyze_collection(
                collection,
                manifest,
                release=manifest.get("release"),
                ref=target.get("ref"),
                ref_type=target.get("ref_type", "tag"),
                branches=target.get("branches"),
                support_status=target.get("support_status"),
                release_line=target.get("release_line"),
                parent_project=target.get("parent_project"),
                scope_note=target.get("scope_note"),
                target_id=target.get("id"),
                output=None,
                cache_dir=args.cache_dir,
                refresh=args.refresh,
                tag_cache=tag_cache,
                branch_cache=branch_cache,
            )
            render_report(artifact, target_dir)
            export_openacr(artifact, target_dir)
            render_acr_narrative(artifact, target_dir)
            analyses.append(artifact)
        render_landing(analyses, output, targets)
        for artifact in analyses:
            summary = artifact["summary"]
            print(
                f'{artifact["target"]["release"]}: {summary["by_applicability"]} · '
                f'{summary["fix_included_in_target"]} fixes in target'
            )
        print(f"Wrote {len(analyses)} reports and the cross-target matrix to {output}/index.html")
    elif args.command == "release-ledger":
        targets = load_json(args.targets)
        release_changes = load_json(args.release_changes) if Path(args.release_changes).exists() else {}
        ledger = collect_and_build_ledger(
            find_drupal_issues, args.project, args.project_id, targets, release_changes,
            args.output, tag_tid=args.tag_tid, since=args.since,
            cache_dir=args.cache_dir, refresh=args.refresh,
        )
        summary = ledger["summary"]
        print(f"Wrote {summary['issues']} closed-fixed transition records to {args.output} "
              f"({summary.get('included', 0)} included in at least one target)")
    elif args.command == "atag-report":
        scope = load_scope(args.scope) if args.scope else None
        result = render_atag_report(load_json(args.collection), args.output, scope=scope)
        print(
            f"Wrote ATAG evidence to {result['index']} "
            f"({result['summary']['issues']} ATAG-tagged issues; "
            f"{result['summary']['missing_accessibility_tag']} missing the Accessibility tag)"
        )
    elif args.command == "criterion-summaries":
        if args.provider == "none":
            print("Criterion AI summaries disabled; deterministic issue-title summaries will be used.")
        else:
            result = summarize_collection(
                load_json(args.collection), args.output,
                provider=args.provider, model=args.model,
                provider_name=args.provider_name, endpoint=args.endpoint,
                token=(
                    os.environ.get("CLOUDFLARE_API_TOKEN")
                    if args.provider == "cloudflare"
                    else os.environ.get("HF_TOKEN")
                ),
            )
            accepted = sum(1 for item in result["criteria"].values() if item.get("status") == "accepted")
            print(f"Wrote {len(result['criteria'])} criterion summaries to {args.output} ({accepted} accepted).")
    elif args.command == "weekly-summary":
        result = generate_weekly(
            args.current_collection,
            previous_collection=args.previous_collection,
            reports=args.reports,
            previous_reports=args.previous_reports,
            context=args.context,
            output=args.output,
            provider=args.provider,
            model=args.model,
            provider_name=args.provider_name,
            endpoint=args.endpoint,
            prompt_version=args.prompt_version,
            date=args.date,
        )
        print(f"Wrote weekly summary to {result['markdown']} (AI status: {result['status']})")
    elif args.command == "openacr-export":
        result = export_openacr(
            load_json(args.analysis), args.output,
            catalog_path=args.catalog, schema_path=args.schema,
        )
        print(f"Wrote validated draft OpenACR to {result['yaml']} ({result['validation']})")
    elif args.command == "openacr-validate":
        result = validate_file(
            args.file, catalog_path=args.catalog, schema_path=args.schema, strict=args.strict
        )
        print(json.dumps(result, indent=2, ensure_ascii=False))
        if not result["valid"]:
            raise SystemExit(1)
    elif args.command == "report":
        analysis = load_json(args.analysis)
        full_collection = load_json(args.collection) if args.collection else None
        render_report(analysis, args.output, css_source=args.css, full_collection=full_collection)
        export_openacr(analysis, args.output)
        render_acr_narrative(analysis, args.output)
        print(f"Wrote static evidence report and OpenACR draft to {args.output}/")
    elif args.command == "component-inventory":
        artifact = build_inventory(
            args.source,
            ref=args.ref,
            ref_type=args.ref_type,
            commit=args.commit,
            profile=args.profile,
            retrieved_at=args.retrieved_at,
        )
        write_json(args.output, artifact)
        counts = artifact["counts"]
        print(
            f"Inventory {args.ref}: {counts['modules_bundled']} modules, {counts['themes_bundled']} themes, "
            f"{counts['modules_installed_by_standard_profile']} modules installed by {args.profile}. Wrote {args.output}"
        )
    elif args.command == "component-compare":
        comparison = compare_inventories(load_json(args.before), load_json(args.after), note=args.note)
        write_json(args.output, comparison)
        print(
            f"Comparison: {len(comparison['added'])} added, {len(comparison['removed'])} removed, "
            f"{len(comparison['changed'])} changed. Package membership only. Wrote {args.output}"
        )
    elif args.command == "lineage-check":
        document = load_lineage(args.file)
        print(f"Validated {len(document['records'])} lineage record(s) in {args.file}")
    elif args.command == "issue-provenance":
        artifact = build_artifact(
            load_json(args.collection),
            inventory_dir=args.inventory_dir,
            cache_dir=args.cache_dir,
            refresh=args.refresh,
        )
        written = write_target_artifacts(
            artifact, load_json(args.targets), args.output, inventory_dir=args.inventory_dir,
        )
        summary = artifact["summary"]
        print(
            f"Provenance: {summary['issues_with_merge_requests']} issues, "
            f"{summary['merge_requests']} merge requests, "
            f"{summary['issues_with_changed_paths']} with changed paths; "
            f"{len(written)} target artifact(s)."
        )
    elif args.command == "review-packet":
        analysis, document, evidence = load_packet_inputs(
            args.analysis, claims_path=args.claims, evidence_paths=args.evidence
        )
        packet = build_packet(analysis, document, evidence)
        write_packet(packet, args.output)
        print(
            f"Wrote review request for {len(packet['claims'])} claim(s) to {args.output} "
            f"(digest {packet_digest(packet)[:12]}); no decision recorded."
        )
    elif args.command == "evidence-import":
        document = load_manifest(args.input)
        targets = targets_from_config(args.targets)
        artifact = build_import(document, targets, source_root=args.source_root)
        save_json(args.output, artifact)
        summary = artifact["summary"]
        print(
            f"Imported {summary['records']} executed scenario(s); "
            f"{summary['target_verified']} target-verified. Wrote {args.output}"
        )
    elif args.command == "evidence-check":
        analysis = load_json(args.analysis)
        target_id = (analysis.get("target") or {}).get("assessment_id") or (analysis.get("assessment") or {}).get("id")
        document = load_claims_document(target_id, args.claims)
        if args.evidence:
            evidence_paths = args.evidence
        else:
            root = Path(__file__).resolve().parents[2] / "data" / "evidence-imports"
            evidence_paths = sorted(root.glob("**/*.json")) if root.exists() else []
        evidence = load_evidence_records(evidence_paths, artifact_type="external-behavioural-evidence-import")
        validation = validate_claims_citations(document, analysis, evidence)
        register = build_claims_report(document, evidence_by_id=evidence, candidates=list(evidence.values()))
        payload = {
            "target_id": target_id,
            "ok": validation["ok"],
            "validation": validation,
            "claims": register["summary"],
            "claim_register": register,
        }
        if args.output:
            save_json(args.output, payload)
        print(json.dumps({
            "ok": payload["ok"],
            "checks": validation["checks"],
            "problems": validation["problems"],
            "claims": register["summary"],
        }, indent=2, ensure_ascii=False))
        if not payload["ok"]:
            raise SystemExit(1)
    elif args.command == "publication-check":
        result = check_publication_readiness(
            args.report_dir,
            claims_path=args.claims,
            approval_path=args.approval,
            require_independent=args.require_independent,
        )
        if args.output:
            save_json(args.output, result)
        print(json.dumps({
            "ready": result["ready"],
            "layers": {name: layer["status"] for name, layer in result["layers"].items()},
            "blockers": result["blockers"],
        }, indent=2, ensure_ascii=False))
        if not result["ready"]:
            raise SystemExit(1)
    elif args.command == "pipeline":
        manifest = load_json(args.manifest)
        output = Path(args.output)
        query = _query_from_args(args, manifest)
        collection = collect_issues(
            manifest, query, output / "collection.json",
            raw_dir=args.raw_dir, cache_dir=args.cache_dir, refresh=args.refresh,
        )
        branches = _split_ids(args.branches) if args.branches else None
        analysis = analyze_collection(
            collection, manifest, args.release,
            branch=args.branch, branches=branches, since=args.since,
            output=None, cache_dir=args.cache_dir, refresh=args.refresh,
        )
        render_report(analysis, output)
        export_openacr(analysis, output)
        render_acr_narrative(analysis, output)
        summary = analysis["summary"]
        print(
            f"Pipeline complete: {summary['findings']} findings, "
            f"{summary['fix_included_in_release']} fixes in {args.release}. "
            f"Open {output / 'index.html'}"
        )


if __name__ == "__main__":
    main()
