#!/usr/bin/env python3
"""Deterministic zero-dependency static site generator for Kairyu Compute."""

from __future__ import annotations

import html
import json
import shutil
from pathlib import Path
from typing import Any

WEBSITE_ROOT = Path(__file__).resolve().parent
WORKSPACE_ROOT = WEBSITE_ROOT.parent
SNAPSHOT_REGISTRY_ROOT = WEBSITE_ROOT / "registry_snapshot"
PARENT_REGISTRY_ROOT = WORKSPACE_ROOT / "registry"
REGISTRY_ROOT = PARENT_REGISTRY_ROOT if (PARENT_REGISTRY_ROOT / "projects").is_dir() else SNAPSHOT_REGISTRY_ROOT
SRC_ROOT = WEBSITE_ROOT / "src"
DIST_ROOT = WEBSITE_ROOT / "dist"

NAV_ITEMS = [
    ("Home", "/"),
    ("About", "/about/"),
    ("Projects", "/projects/"),
    ("Compatibility", "/compatibility/"),
    ("Benchmarks", "/benchmarks/"),
    ("Engineering", "/engineering/"),
    ("Upstream", "/upstream/"),
    ("Contribute", "/contribute/"),
    ("Governance", "/governance/"),
    ("Licensing", "/licensing/"),
]

NONCOMMERCIAL_POSITIONING_PARAGRAPHS = [
    "Kairyu Compute is a non-commercial research initiative focused on reducing the computational and memory requirements of established scientific software.",
    "We develop, validate, and maintain compatible downstream flavors of existing bioinformatics applications, with particular attention to resource-constrained execution and modern processor architectures.",
    "The original upstream projects remain the authoritative sources for their respective scientific methods. Kairyu preserves their attribution, licensing requirements, and scientific behavior within explicitly tested compatibility contracts.",
    "Where appropriate, we contribute independently validated improvements to upstream maintainers. Downstream distributions are maintained according to demonstrated research needs, available resources, and community participation.",
    "Kairyu does not seek to replace the original software projects or establish a competing scientific software standard.",
]


def esc(val: Any) -> str:
    return html.escape(str(val), quote=True)


def sync_registry_snapshot() -> None:
    if not (PARENT_REGISTRY_ROOT / "projects").is_dir():
        return
    for sub in ("projects", "patches"):
        src_dir = PARENT_REGISTRY_ROOT / sub
        dst_dir = SNAPSHOT_REGISTRY_ROOT / sub
        dst_dir.mkdir(parents=True, exist_ok=True)
        expected = {p.name: p.read_text(encoding="utf-8") for p in sorted(src_dir.glob("*.json"))}
        for existing in list(dst_dir.glob("*.json")):
            if existing.name not in expected:
                existing.unlink()
        for name, content in expected.items():
            target = dst_dir / name
            if not target.exists() or target.read_text(encoding="utf-8") != content:
                target.write_text(content, encoding="utf-8")


def load_registry() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    sync_registry_snapshot()
    projects = [
        json.loads(p.read_text(encoding="utf-8"))
        for p in sorted((REGISTRY_ROOT / "projects").glob("*.json"))
    ]
    patches = [
        json.loads(p.read_text(encoding="utf-8"))
        for p in sorted((REGISTRY_ROOT / "patches").glob("*.json"))
    ]
    return projects, patches


def render_table(
    table_id: str,
    caption: str,
    headers: list[str],
    rows: list[list[str]],
) -> str:
    style_vars = "; ".join(f'--label-{idx + 1}: "{esc(h)}"' for idx, h in enumerate(headers))
    head_html = "".join(f'<th scope="col">{esc(h)}</th>' for h in headers)
    body_rows = []
    for r in rows:
        cells = [f'<th scope="row">{r[0]}</th>'] + [f"<td>{c}</td>" for c in r[1:]]
        body_rows.append(f"<tr>{''.join(cells)}</tr>")
    return f"""<div tabindex="0" role="region" aria-labelledby="{esc(table_id)}" class="table-wrapper">
  <table class="data-table" style="{style_vars}">
    <caption id="{esc(table_id)}">{esc(caption)}</caption>
    <thead><tr>{head_html}</tr></thead>
    <tbody>
      {"".join(body_rows)}
    </tbody>
  </table>
</div>"""


def render_layout(
    route: str,
    page_title: str,
    description: str,
    main_heading: str,
    body_html: str,
) -> str:
    nav_links = []
    for label, href in NAV_ITEMS:
        current = ' aria-current="page"' if href == route else ""
        nav_links.append(f'<li><a href="{esc(href)}"{current}>{esc(label)}</a></li>')

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <script>
  try {{
    var s = localStorage.getItem("color-scheme");
    if (s === "light" || s === "dark") {{
      document.querySelector('meta[name="color-scheme"]').content = s;
    }}
  }} catch (e) {{}}
  </script>
  <title>{esc(page_title)} | Kairyu Compute</title>
  <meta name="description" content="{esc(description)}">
  <meta property="og:title" content="{esc(page_title)} | Kairyu Compute">
  <meta property="og:description" content="{esc(description)}">
  <meta property="og:image" content="/assets/brand/social-preview.svg">
  <link rel="icon" type="image/svg+xml" href="/assets/brand/favicon.svg">
  <link rel="stylesheet" href="/styles/site.css">
  <script src="/scripts/site.js" defer></script>
</head>
<body>
  <a href="#main-heading" class="skip-link visually-hidden">Skip to main content</a>
  <div class="pre-release-banner" role="note" aria-label="Release status">
    <div class="pre-release-banner-inner">
      <span class="status-pill">Open-source RC</span>
      <span>Public release candidates on GitHub under <code>kairyu-compute</code>, preserving all upstream licenses and third-party notices.</span>
    </div>
  </div>
  <header class="site-header">
    <div class="header-inner">
      <a class="site-logo" href="/">
        <img src="/assets/brand/kairyu-mark.svg" alt="" width="32" height="32">
        <span>Kairyu Compute</span>
        <span class="ja-tag" lang="ja">海流</span>
      </a>
      <nav class="site-nav" aria-label="Primary">
        <button class="menu-button" type="button" popovertarget="site-menu" popovertargetaction="toggle" aria-controls="site-menu">
          <span>Menu</span>
        </button>
        <ul id="site-menu" class="site-menu" popover="auto">
          {"".join(nav_links)}
        </ul>
      </nav>
      <div class="header-actions">
        <button class="theme-toggle" type="button" data-theme-toggle aria-label="Switch color theme">
          <span data-theme-label>Dark</span>
        </button>
      </div>
    </div>
  </header>
  <main>
    <h1 id="main-heading" tabindex="-1">{esc(main_heading)}</h1>
    {body_html}
  </main>
  <footer class="site-footer">
    <div class="footer-inner">
      <div>Kairyu Compute (<span lang="ja">海流</span>) | Open-source research software</div>
      <div>Project site: <code>https://kairyu-compute.github.io/</code> | Source: <code>https://github.com/kairyu-compute</code></div>
    </div>
  </footer>
</body>
</html>
"""


def build_home(projects: list[dict[str, Any]], patches: list[dict[str, Any]]) -> str:
    mission_html = "".join(f"<p>{esc(p)}</p>" for p in NONCOMMERCIAL_POSITIONING_PARAGRAPHS)
    project_cards = []
    for proj in projects:
        suite = esc(proj["suite"])
        cli_name = esc(proj["cli_name"])
        codename = esc(proj["codename"])
        group = esc(proj["animal_group"])
        mac_p = esc(proj["platforms"]["macos-arm64"]["performance_validation"])
        lin_arm_b = esc(proj["platforms"]["linux-arm64"]["build"])
        lin_x64_p = esc(proj["platforms"]["linux-x86_64"]["performance_validation"])
        plat_note = (
            f'Derived from {esc(proj["upstream"]["name"])} <code>v{esc(proj["upstream"]["version"])}</code> '
            f'(CLI <code>{cli_name}</code>; internal codename <code>{codename}</code>, <code>{group}</code>). '
            f'Release candidate <code>{esc(proj["version"]["release_version"])}</code> is <code>{mac_p}</code> on macOS Apple Silicon '
            f'and <code>{lin_x64_p}</code> on bare-metal Linux x86-64, with Linux ARM64 CI <code>{lin_arm_b}</code> for build and differential parity.'
        )
        project_cards.append(f"""  <article class="card">
    <h3>{suite}: {esc(proj["display_name"])}</h3>
    <p><span class="status-pill is-gated">{esc(proj["status"])}</span> <span class="status-pill">{esc(proj["development_category"])}</span> <span class="status-pill">{esc(proj["license"]["spdx"])}</span></p>
    <p>{esc(proj["summary"])}</p>
    <p>{plat_note}</p>
    <p><a href="/projects/">Inspect project record</a> | <a href="/compatibility/">View platform matrix</a></p>
  </article>""")
    return f"""
<p class="lead">Kairyu Compute investigates computational bottlenecks in established scientific software, focusing on memory consumption, data movement, native execution, and hardware portability across genomic, transcriptomic, and protein sequence analysis.</p>

<h2>Mission and non-commercial research scope</h2>
<blockquote>
{mission_html}
</blockquote>

<div class="notice-box">
  <strong>Demonstrated evidence vs next milestones:</strong> All <code>{len(projects)}</code> active release candidates (<code>36</code> <code>Kairyu-DNA</code> <code>kd-*</code> packages + <code>1</code> cross-domain <code>Kairyu-Prot</code> package <code>kp-MMseqs2</code>, each with a unique internal breed codename; <code>kd-Red</code> / codename <code>SamoyedMask</code> remains held pending upstream repository license confirmation), the 3-crate <code>Kairyu Core 0.1.0rc1</code> workspace (<code>MIT OR Apache-2.0</code>), and the 3-patch <code>Dfam-consortium/RMBlast 3.1.0</code> Rust series are verified across three-platform public CI (<code>38/38</code> green on <code>HEAD</code>), quiet-host <code>N = 3</code> benchmarks on both Apple Silicon (<code>macos-arm64</code>) and bare-metal Linux <code>x86-64</code> (<code>Intel Xeon E5-1630 v3</code>, <code>Ubuntu 26.04.1 LTS</code>, <code>Linux 7.0</code>, <code>linux_proc_pss_rss</code>), and <code>35</code>-stage chained end-to-end pipelines (<code>22</code> baseline + <code>13</code> Wave 4 stages) on both platforms. Full real mammalian genome qualification covers <code>17</code> <code>Kairyu-DNA</code> tools on <code>GIAB HG002</code> human HiFi / <code>v5.0q_stvar</code> and <code>Ensembl 113</code> mouse <code>chr19</code> strains on both Apple Silicon and Xeon <code>x86-64</code> (plus <code>kd-Clair3</code> GIAB C-helper parity = <code>18</code> real-data registry records), including live kernel <code>cgroup v2</code> (<code>MemorySwapMax=0</code>) stock-OOM-vs-Kairyu-survival verification and <code>17/17</code> enforced <code>8 GiB</code> and <code>16 GiB</code> tier qualification (<code>37/37</code> verified at <code>32 GiB</code>). Bare-metal Linux <code>arm64</code> server throughput, <code>64 GiB</code> concurrency tiers, cross-domain transfer to <code>Kairyu-RNA</code> (<code>kr-Trinity</code> / <code>CalicoRNA</code>) and <code>Kairyu-Prot</code> (<code>kp-HMMER</code> / <code>OwlHMM</code>), and upstream patch acceptance remain active milestones.
</div>

<div class="card-grid">
{"".join(project_cards)}
  <article class="card">
    <h3>Optional primitives: Kairyu Core <code>0.1.0rc1</code></h3>
    <p><span class="status-pill is-gated">release-candidate</span> <span class="status-pill">MIT OR Apache-2.0</span></p>
    <p>Standalone 3-crate Rust workspace (<code>kairyu-mem-budget</code> with C-ABI staticlib, <code>kairyu-bam-io</code>, and <code>kairyu-faidx-io</code>) with zero <code>libhts</code> linkage, zero animal branding, and 3-platform CI verification across macOS ARM64, Linux ARM64, and Linux x86-64.</p>
    <p><a href="/engineering/">Read Core design</a></p>
  </article>
  <article class="card">
    <h3>Qualification &amp; patches: Kairyu Lab</h3>
    <p><span class="status-pill is-gated">{len(patches)} tracked patch series</span></p>
    <p>Validates application-specific scientific invariants, five evidence classes, and resource-performance frontiers without adding production dependencies to upstream tools.</p>
    <p><a href="/benchmarks/">Review qualification tiers</a> | <a href="/upstream/">Inspect patch registry</a></p>
  </article>
</div>

<h2>Upstream-first workflow keeps downstream changes temporary where accepted</h2>
<figure class="diagram-figure">
  <img src="/assets/diagrams/upstream-lifecycle.svg" alt="Diagram showing eight stages from pinned upstream commit through profiling, validation, upstream review, and retirement of downstream patches." width="860" height="290">
  <figcaption>Figure 1. Downstream flavors preserve authoritative upstream science while returning portable improvements to upstream maintainers.</figcaption>
</figure>
"""


def build_about() -> str:
    ecosystem_rows = [
        [
            "<code>Bioconda</code> &amp; <code>aarchbio</code>",
            "Cross-architecture native packages and containers",
            "Reuse existing distribution channels rather than duplicating package ecosystems",
        ],
        [
            "<code>nf-core</code>",
            "Portable, validated Nextflow bioinformatics workflows",
            "Preserve CLI and file-format contracts so Kairyu flavors integrate into existing pipelines",
        ],
        [
            "<code>noodles</code>",
            "Pure-Rust genomic format readers and indexers",
            "Reuse directly as a foundational library (used in <code>kd-Sniffles2 0.2.0rc1</code>, codename <code>LagottoSV</code>)",
        ],
        [
            "<code>Rust-Bio</code>",
            "Rust sequence algorithms and biological data structures",
            "Reuse established computational primitives instead of reimplementing standard algorithms",
        ],
        [
            "<code>omics-rust</code> (<code>rsomics-*</code>)",
            "Rust reimplementations with differential parity tests, <code>&gt; 1.0x</code> speed gates, and 4-platform CI",
            "Valued technical reference; Kairyu differs by maintaining upstream-compatible flavors across languages, valuing memory-enabling runs along the resource-performance frontier, and collaborating directly with official upstream maintainers",
        ],
    ]
    eco_table = render_table(
        "ecosystem-table-caption",
        "Relationship between Kairyu Compute and existing open-source initiatives",
        ["Initiative", "Existing contribution", "Relationship to Kairyu Compute"],
        ecosystem_rows,
    )
    return f"""
<p class="lead">Kairyu Compute (<span lang="ja">海流</span>, ocean current) bridges the gap between software that can execute on modern hardware and software that executes efficiently within the memory, storage, and compute limits available to researchers.</p>

<h2>Three technical layers separate applications, execution primitives, and qualification</h2>
<figure class="diagram-figure">
  <img src="/assets/diagrams/three-layer-architecture.svg" alt="Diagram showing Kairyu Bio suites across Kairyu-DNA (kd-*), Kairyu-RNA (kr-*), and Kairyu-Prot (kp-*) with internal Canidae, Felidae, and Aves codenames, optional Kairyu Core execution primitives, and decoupled Kairyu Lab qualification." width="860" height="330">
  <figcaption>Figure 2. Kairyu Core is an optional implementation layer governed by the Two-Consumer Rule; Kairyu Lab qualifies applications without becoming a runtime dependency.</figcaption>
</figure>

<h2>Kairyu Bio organizes packages into three molecular suites with internal animal-group codenames</h2>
<p>Within Kairyu Bio, user-facing packages use explicit suite prefixes (<code>kd-*</code> for <code>Kairyu-DNA</code>, <code>kr-*</code> for <code>Kairyu-RNA</code>, and <code>kp-*</code> for <code>Kairyu-Prot</code>) so every CLI and repository name identifies its upstream tool immediately. Breed and species names remain preserved as internal <code>codename</code> metadata organized by <code>animal_group</code> (<code>Canidae</code> and <code>Felidae</code> are taxonomic families, whereas <code>Aves</code> is a class). <code>Kairyu Core</code> and <code>Kairyu Lab</code> carry no animal branding:</p>
<ul>
  <li><strong><code>Kairyu-DNA</code> (<code>kd-*</code>, internal group <code>Canidae</code>, <code>36</code> active CI-verified packages + <code>1</code> held reference)</strong>: Tracking, searching, assembling, polishing, scaffolding, comparing, and annotating genomes across <code>10</code> core genomics tools (<code>kd-Sniffles2</code> / <code>LagottoSV</code>, <code>kd-WhatsHap</code> / <code>ShibaHap</code>, <code>kd-SAMtools</code> / <code>CollieBAM</code>, <code>kd-mosdepth</code> / <code>CorgiCov</code>, <code>kd-BCFtools</code> / <code>AkitaVCF</code>, <code>kd-minimap2</code> / <code>WhippetMap</code>, <code>kd-Flye</code> / <code>HuskyAsm</code>, <code>kd-SeqKit</code> / <code>KishuSeq</code>, <code>kd-pyfaidx</code> / <code>KaiIndex</code>, <code>kd-BEDTools</code> / <code>SheltieBed</code>), <code>10</code> genome annotation tools (<code>kd-miniprot</code> / <code>VizslaProt</code>, <code>kd-GffRead</code> / <code>SpitzGFF</code>, <code>kd-Liftoff</code> / <code>DingoLift</code>, <code>kd-Prodigal</code> / <code>TervurenCDS</code>, <code>kd-TRF</code> / <code>TollerTR</code>, <code>kd-AUGUSTUS</code> / <code>BriardGene</code>, <code>kd-RepeatMasker</code> / <code>PumiMask</code>, <code>kd-RepeatModeler</code> / <code>MudiRepeat</code>, <code>kd-BRAKER4</code> / <code>KelpieGene</code>, <code>kd-EDTA</code> / <code>KleeKaiTE</code>), and <code>16</code> Wave 4 expansion tools covering long-read assembly &amp; Hi-C scaffolding (<code>kd-hifiasm</code> / <code>MalamuteAsm</code>, <code>kd-YaHS</code> / <code>SalukiHiC</code>, <code>kd-purge_dups</code> / <code>BasenjiPurge</code>), polishing, reference scaffolding &amp; completeness (<code>kd-Racon</code> / <code>PointerPol</code>, <code>kd-RagTag</code> / <code>SetterScaf</code>, <code>kd-compleasm</code> / <code>SpanielQC</code>), comparative genomics &amp; synteny (<code>kd-minigraph</code> / <code>GreyhoundPG</code>, <code>kd-MUMmer4</code> / <code>BeagleMUM</code>, <code>kd-SyRI</code> / <code>AiredaleSyn</code>), short-read QC, mapping &amp; variant calling/benchmarking (<code>kd-fastp</code> / <code>BorzoiQC</code>, <code>kd-Truvari</code> / <code>WeimaranerSV</code>, <code>kd-bwa-mem2</code> / <code>DobermanMap</code>, <code>kd-Clair3</code> / <code>BorderCall</code>), and metagenomics/short-read assembly (<code>kd-Kraken2</code> / <code>HeelerTax</code>, <code>kd-MEGAHIT</code> / <code>KuvaszMeta</code>, <code>kd-SPAdes</code> / <code>ShikokuAsm</code>), alongside a 3-patch upstream series for <code>Dfam-consortium/RMBlast 3.1.0</code>. One package (<code>kd-Red</code> / codename <code>SamoyedMask</code>) remains strictly held as a research reference pending explicit upstream license confirmation.</li>
  <li><strong><code>Kairyu-RNA</code> (<code>kr-*</code>, internal group <code>Felidae</code>, 8 planned packages)</strong>: Resolving dynamic transcriptional patterns, led by provisional flagship <code>kr-Trinity</code> (codename <code>CalicoRNA</code>), alongside provisional <code>kr-STAR</code> (<code>SiameseMap</code>), <code>kr-Salmon</code> (<code>LynxQuant</code>), <code>kr-StringTie</code> (<code>BengalTie</code>), <code>kr-IsoQuant</code> (<code>BobtailLR</code>), <code>kr-featureCounts</code> (<code>TabbyCount</code>), <code>kr-TransDecoder</code> (<code>MaineORF</code>), and internal research reference <code>kr-rMATS-turbo</code> (<code>JaguarSplice</code>).</li>
  <li><strong><code>Kairyu-Prot</code> (<code>kp-*</code>, internal group <code>Aves</code>, 1 active + 7 planned packages)</strong>: Recognizing evolutionary and structural relationships, anchored by first active CI-verified release candidate <code>kp-MMseqs2</code> (codename <code>HarrierCluster</code>, shared across protein and translated/nucleotide DNA search) alongside provisional flagships <code>kp-HMMER</code> (codename <code>OwlHMM</code>) and <code>kp-InterProScan</code> (codename <code>KestrelDomain</code>), provisional <code>kp-DIAMOND</code> (<code>ApusAlign</code>), <code>kp-Foldseek</code> (<code>HeronFold</code>), <code>kp-eggNOG-mapper</code> (<code>RavenGO</code>), and internal research references <code>kp-SignalP</code> (<code>KitePeptide</code>) and <code>kp-DeepTMHMM</code> (<code>CraneTopo</code>).</li>
</ul>
<p>Unstarted names are provisional technical identifiers; inclusion in research surveys never implies redistribution permission for academically restricted upstream tools.</p>

<h2>Relationship to existing bioinformatics ecosystems</h2>
<p>Kairyu Compute does not claim to be the first initiative combining modern systems programming, bioinformatics optimization, and differential compatibility testing.</p>
{eco_table}
"""


def build_projects(projects: list[dict[str, Any]]) -> str:
    rows = []
    for p in projects:
        mac = p["platforms"]["macos-arm64"]
        lin_arm = p["platforms"]["linux-arm64"]
        lin_x64 = p["platforms"]["linux-x86_64"]
        rows.append([
            f'<strong>{esc(p["suite"])}: {esc(p["display_name"])}</strong><br>CLI: <code>{esc(p["cli_name"])}</code> | Codename: <code>{esc(p["codename"])}</code> (<code>{esc(p["animal_group"])}</code>)',
            f'{esc(p["upstream"]["name"])} <code>v{esc(p["upstream"]["version"])}</code>',
            f'<span class="status-pill is-gated">{esc(p["status"])}</span><br><code>{esc(p["development_category"])}</code>',
            f'macOS ARM64: <code>{esc(mac["build"])}</code><br>Linux ARM64: <code>{esc(lin_arm["build"])}</code><br>Linux x86-64: <code>{esc(lin_x64["build"])}</code>',
            f'Mode: <code>{esc(p["memory_budget"]["mode"])}</code><br>License: <code>{esc(p["license"]["spdx"])}</code>',
            f'Public: <code>{str(p["release"]["public"]).lower()}</code>; Approval: <code>{esc(p["release"]["institutional_approval"])}</code>',
        ])
    table = render_table(
        "projects-table-caption",
        "Active Kairyu Bio projects tracked in kairyu-registry",
        ["Suite, package & codename", "Upstream origin", "Status & category", "Platform build states", "Memory budget & license", "Release gate"],
        rows,
    )

    flagship_rows = [
        ["<code>kd-Sniffles2</code> (<code>LagottoSV</code>)", "<code>Kairyu-DNA</code> (<code>Canidae</code>)", "<code>Sniffles2</code> (<code>MIT</code>)", "Structural variants", "Open-source RC (<code>0.2.0rc1</code>, Rust <code>cp311-abi3</code>)"],
        ["<code>kd-WhatsHap</code> (<code>ShibaHap</code>)", "<code>Kairyu-DNA</code> (<code>Canidae</code>)", "<code>WhatsHap</code> (<code>MIT</code>)", "Haplotype phasing &amp; tagging", "Open-source RC (<code>0.2.0rc1</code>, Rust <code>cp311-abi3</code> + Cython fallback)"],
        ["<code>kr-Trinity</code> (<code>CalicoRNA</code>)", "<code>Kairyu-RNA</code> (<code>Felidae</code>)", "<code>Trinity</code> (<code>BSD-3-Clause</code>)", "De novo transcriptome assembly", "Provisional flagship (Phase 0 profiling planned)"],
        ["<code>kp-HMMER</code> (<code>OwlHMM</code>)", "<code>Kairyu-Prot</code> (<code>Aves</code>)", "<code>HMMER</code> (<code>BSD-3-Clause</code>)", "Profile HMM sequence search", "Provisional flagship (Phase 0 profiling planned)"],
        ["<code>kp-InterProScan</code> (<code>KestrelDomain</code>)", "<code>Kairyu-Prot</code> (<code>Aves</code>)", "<code>InterProScan</code> (<code>Apache-2.0</code> core)", "Protein domain annotation", "Provisional flagship (excludes proprietary third-party plugins)"],
    ]
    flagship_table = render_table(
        "flagship-roadmap-caption",
        "Preferred five-flagship Kairyu Bio lineup across Kairyu-DNA, Kairyu-RNA, and Kairyu-Prot",
        ["Flagship (internal codename)", "Suite (taxonomy)", "Upstream & license", "Scientific function", "Current stage"],
        flagship_rows,
    )

    details = []
    for p in projects:
        lims = "".join(f"<li>{esc(item)}</li>" for item in p["limitations"])
        ev = p["evidence_classes"]
        tiers = p["qualification_tiers"]
        details.append(f"""
<h2>{esc(p["suite"])}: {esc(p["display_name"])}</h2>
<p>{esc(p["summary"])}</p>
<ul>
  <li><strong>CLI &amp; internal codename</strong>: <code>{esc(p["cli_name"])}</code> (codename <code>{esc(p["codename"])}</code>; internal taxonomy <code>{esc(p["animal_group"])}</code> / <code>{esc(p["molecular_domain"].upper())}</code>)</li>
  <li><strong>Upstream repository</strong>: <code>{esc(p["upstream"]["repository"])}</code> (commit <code>{esc(p["upstream"]["commit"])}</code>)</li>
  <li><strong>Release candidate &amp; category</strong>: <code>{esc(p["version"]["release_version"])}</code> (<code>{esc(p["development_category"])}</code>; artifacts local only: <code>{str(p["release"]["artifacts_local_only"]).lower()}</code>)</li>
  <li><strong>Memory budget contract</strong>: <code>{esc(p["memory_budget"]["mode"])}</code> ({esc(p["memory_budget"]["notes"])})</li>
  <li><strong>Evidence classes</strong>: Correctness <code>{esc(ev["correctness"])}</code>, Time <code>{esc(ev["time"])}</code>, Memory <code>{esc(ev["memory"])}</code>, I/O <code>{esc(ev["io"])}</code>, Portability <code>{esc(ev["portability"])}</code></li>
  <li><strong>Qualification tiers</strong>: 8 GiB <code>{esc(tiers["8GiB"])}</code>, 16 GiB <code>{esc(tiers["16GiB"])}</code>, 32 GiB <code>{esc(tiers["32GiB"])}</code>, 64 GiB <code>{esc(tiers["64GiB"])}</code></li>
  <li><strong>License and attribution</strong>: <code>{esc(p["license"]["spdx"])}</code>; {esc(p["license"]["copyright_status"])}</li>
</ul>
<h3>Declared scope limits</h3>
<ul>{lims}</ul>
""")
    return f"""
<p class="lead">Active project entries below are generated directly from <code>kairyu-registry</code>. Provisional flagships enter active development only after Phase 0 profiling and license audits confirm a concrete opportunity.</p>
{table}
<h2>Cross-domain five-flagship roadmap</h2>
{flagship_table}
{"".join(details)}
"""


def build_compatibility(projects: list[dict[str, Any]]) -> str:
    rows = []
    for p in projects:
        for plat_name, pdata in p["platforms"].items():
            rows.append([
                f'{esc(p["suite"])}: {esc(p["display_name"])} (<code>{esc(plat_name)}</code>)<br>CLI: <code>{esc(p["cli_name"])}</code> | Codename: <code>{esc(p["codename"])}</code>',
                f'<code>{esc(pdata["build"])}</code>',
                f'<code>{esc(pdata["scientific_validation"])}</code>',
                f'<code>{esc(pdata["performance_validation"])}</code>',
                esc(pdata.get("hardware_tested", "None")),
                esc(pdata.get("notes", "")),
            ])
    table = render_table(
        "compat-table-caption",
        "Verified operating-system and architecture support matrix",
        ["Target", "Build", "Scientific validation", "Performance validation", "Tested hardware", "Notes"],
        rows,
    )
    return f"""
<p class="lead">Platforms stay marked <code>not-tested</code> until automated builds and differential validation pass on that OS and CPU architecture.</p>
{table}
<div class="notice-box">
  <strong>Policy on virtualized, CI, and bare-metal Linux environments:</strong> GitHub Actions runners (<code>ubuntu-24.04-arm</code> and <code>ubuntu-24.04</code>) and virtualized Linux ARM64 guests verify compilation, <code>cp311-abi3</code> wheel compatibility, and differential parity only. All <code>37</code> <code>linux-x86_64</code> <code>local-rc-verified</code> performance claims and live <code>cgroup v2</code> <code>8 GiB</code> / <code>16 GiB</code> / <code>32 GiB</code> tiers were measured directly on dedicated bare-metal hardware (<code>Intel Xeon E5-1630 v3</code>, <code>32 GiB</code> ECC RAM, <code>Ubuntu 26.04.1 LTS</code>, <code>Linux 7.0</code>); bare-metal <code>linux-arm64</code> server performance remains <code>not-tested</code>.
</div>
"""


def build_benchmarks(projects: list[dict[str, Any]]) -> str:
    flagship = projects[0]
    gate = flagship["release"]["public_benchmark_release"]
    evidence_rows = [
        ["<code>Correctness</code>", "Upstream differential parity under per-application contracts, synthetic edge cases, negative controls, and GA4GH truth-set checks where applicable"],
        ["<code>Time</code>", "End-to-end wall time, user and kernel CPU time, and <code>N &gt;= 3</code> repeated trials (median, min, max, IQR) under exclusive lock serialization"],
        ["<code>Memory</code>", "OS-specific peak footprint (macOS <code>ri_phys_footprint</code> vs Linux <code>PSS</code>/<code>RSS</code>), swap activity, declared budget mode, and completion within tier limits"],
        ["<code>I/O</code>", "Bytes read and written, temporary scratch storage, storage medium (NVMe SSD, external SSD, HDD), cache state, and storage contention"],
        ["<code>Portability</code>", "Build and scientific parity across explicitly identified OS/CPU targets, separating VM functional checks from physical server performance"],
    ]
    evidence_table = render_table(
        "evidence-classes-caption",
        "Five required classes of qualification evidence in Kairyu Lab",
        ["Evidence class", "Required measurements"],
        evidence_rows,
    )
    tier_rows = [
        ["<code>8 GiB</code>", "Entry laptop or constrained container", "<code>local-rc-verified</code> for all <code>17</code> real-data mammalian tools via live Linux <code>cgroup v2</code> (<code>MemoryMax=8G</code>, <code>MemorySwapMax=0</code>, <code>0</code> OOM kills, max peak <code>1,678.1 MiB</code>); <code>planned</code> for the remaining <code>20</code> tools"],
        ["<code>16 GiB</code>", "Conventional research laptop", "<code>local-rc-verified</code> for all <code>17</code> real-data mammalian tools via live Linux <code>cgroup v2</code> (<code>MemoryMax=16G</code>, <code>MemorySwapMax=0</code>, <code>0</code> OOM kills, max peak <code>2,357.5 MiB</code>); <code>planned</code> for the remaining <code>20</code> tools"],
        ["<code>32 GiB</code>", "Personal workstation", "<code>local-rc-verified</code> across all <code>37/37</code> active tools on bare-metal <code>Intel Xeon E5-1630 v3</code> (<code>32 GiB</code> ECC RAM, <code>N = 3</code> quiet-host + <code>35/35</code> chained E2E stages, <code>0</code> parity diffs)"],
        ["<code>64 GiB</code>", "Shared compute node or cloud instance", "<code>planned</code> (high-concurrency scaling on 64 GiB+ Linux servers not yet tested)"],
    ]
    tier_table = render_table(
        "qualification-tiers-caption",
        "Hardware memory qualification tiers and current verification coverage",
        ["Memory tier", "Target hardware class", "Qualification status & verified evidence"],
        tier_rows,
    )
    return f"""
<p class="lead">Kairyu Lab characterizes the resource-performance frontier across defined memory constraints rather than reporting unconstrained peak speed alone.</p>

<div class="notice-box">
  <strong>Benchmark disclosure status:</strong> <code>{esc(gate)}</code>. Qualified release-candidate measurements on public <code>GIAB HG002</code> and <code>Ensembl 113</code> mouse chromosomes are verified across both Apple Silicon (<code>macos-arm64</code>) and bare-metal Linux <code>x86-64</code> (including live kernel <code>cgroup v2</code> <code>MemorySwapMax=0</code> OOM-vs-survival checks) and published on GitHub under <code>kairyu-compute</code>.
</div>

<h2>Resource-performance frontier values memory-enabling execution</h2>
<p>An implementation can be valuable to researchers even at <code>&lt;= 1.0x</code> upstream speed when it substantially reduces resident RAM and allows an otherwise impossible analysis to complete on a laptop or shared workstation. Every qualified project therefore reports the best verified execution time and scientific parity across defined memory budgets alongside matched-configuration baselines.</p>

<h2>Five required classes of qualification evidence</h2>
{evidence_table}

<h2>Hardware memory qualification tiers</h2>
{tier_table}

<h2>Cross-OS memory accounting discipline</h2>
<ul>
  <li><strong>macOS Apple Silicon</strong>: Simultaneous process-tree sum of <code>ri_phys_footprint</code> via Darwin <code>libproc</code>, plus per-PID <code>ri_lifetime_max_phys_footprint</code> and reconciled <code>wait4</code> child CPU times.</li>
  <li><strong>Linux</strong>: Compiled C11 process-tree monitor reporting Proportional Set Size (<code>PSS</code>) and Resident Set Size (<code>RSS</code>) from <code>/proc/&lt;pid&gt;/smaps_rollup</code> and <code>/proc/&lt;pid&gt;/status</code> plus kernel <code>cgroup v2</code> <code>memory.peak</code> and <code>memory.events</code>, never equated numerically with macOS <code>phys_footprint</code>.</li>
</ul>
"""


def build_engineering() -> str:
    cat_rows = [
        ["<code>native-build</code>", "Unmodified upstream software compiled and packaged for a target platform"],
        ["<code>compatibility-flavor</code>", "Upstream software carrying targeted build, dependency, and platform adaptations"],
        ["<code>optimized-flavor</code>", "Upstream-derived implementation with validated memory, I/O, or compute improvements ( including Rust <code>cp311-abi3</code> hot-path rebuilds where faster)"],
        ["<code>upstream-integration</code>", "Validated improvements accepted into the official upstream project, retiring redundant downstream patches"],
    ]
    cat_table = render_table(
        "dev-categories-caption",
        "Four Kairyu Bio development categories",
        ["Category", "Description"],
        cat_rows,
    )
    budget_rows = [
        ["<code>Advisory</code>", "Task scheduler estimates working sets and regulates concurrency near the target without a hard allocator cap"],
        ["<code>Accounted</code>", "Participating arenas and queues acquire byte reservations from a bounded pool before growing or spilling to disk"],
        ["<code>Enforced</code>", "Execution is constrained by an independent OS or container ceiling (such as Linux <code>cgroup v2 memory.max</code>)"],
    ]
    budget_table = render_table(
        "budget-modes-caption",
        "Explicit memory-budget semantics in Kairyu Core",
        ["Budget mode", "Operational behavior"],
        budget_rows,
    )
    return f"""
<p class="lead">Kairyu Compute pairs pragmatic intervention sizing with a strict Two-Consumer Extraction Rule so shared engineering never turns into premature framework bloat.</p>

<h2>Four development categories and pragmatic Rust acceleration</h2>
{cat_table}
<p>Kairyu imposes no blanket requirement to rewrite every tool in Rust, yet actively rebuilds CPU- and memory-bound hot paths in Rust (validated across <code>11</code> Rust-backed release candidates including PyO3 <code>cp311-abi3</code> wheels in <code>kd-Sniffles2</code>, <code>kd-WhatsHap</code>, <code>kd-pyfaidx</code>, <code>kd-Liftoff</code>, <code>kd-RagTag</code>, and <code>kd-Truvari</code>, C/C++ FFI static libraries, CGo linkage, pure-Rust binaries, and the 3-crate <code>Kairyu Core 0.1.0rc1</code> workspace, alongside <code>26</code> C/C++/Cython/Perl/Python/Snakemake flavors) whenever profiling shows measurable runtime and memory improvements under exact upstream compatibility contracts.</p>

<h2>Compatibility intervention ladder</h2>
<figure class="diagram-figure">
  <img src="/assets/diagrams/intervention-ladder.svg" alt="Six-level compatibility intervention ladder from unmodified native build up to substantive execution redesign." width="820" height="340">
  <figcaption>Figure 3. Projects enter at the lowest level that eliminates the measured constraint and keep upstream patches free of mandatory Kairyu runtime dependencies.</figcaption>
</figure>

<h2>Kairyu Core <code>0.1.0rc1</code> and the Two-Consumer Rule</h2>
<p><code>Kairyu Core</code> keeps code inside originating applications until at least <strong>two</strong> independent tools prove concrete reuse. Three validated primitives crossed that gate across the <code>37</code> active release candidates (<code>36</code> <code>Kairyu-DNA</code> + <code>1</code> <code>Kairyu-Prot</code>) and are now extracted in open-source workspace <code>kairyu-compute/kairyu-core</code> (<code>v0.1.0rc1</code>, dual <code>MIT OR Apache-2.0</code>, <code>14</code> permissive crates, <code>0</code> <code>libhts</code>, 3-platform CI verified): <code>kairyu-mem-budget</code> (<code>35</code> budget-aware tools with <code>--memory-budget</code>, Rust + C-ABI staticlib), <code>kairyu-bam-io</code> (<code>4</code> BAM consumers), and <code>kairyu-faidx-io</code> (<code>4</code> FASTA/BGZF consumers). Core defines five architectural areas:</p>
<ul>
  <li><strong>Core Memory</strong>: Distinguishes <code>Advisory</code>, <code>Accounted</code>, and <code>Enforced</code> memory budgets (see below) alongside compact arenas, sparse arrays, and controlled disk spill.</li>
  <li><strong>Core I/O</strong>: Performs minimal field decoding and native pre-filtering at the <code>HTSlib</code> or <code>noodles</code> boundary before constructing language-level objects.</li>
  <li><strong>Core Sequence</strong>: Provides semantics-preserving <code>2-bit</code> ACGT, <code>4-bit</code> IUPAC, sparse interval, compact read metadata, and packed protein representations without forcing one universal format.</li>
  <li><strong>Core Execution</strong>: Coordinates memory- and storage-aware task admission within one bounded worker pool with deterministic output collection.</li>
  <li><strong>Core Kernels</strong>: Pairs optional ARM64 NEON, x86 SIMD, SVE, or GPU research kernels with portable scalar reference implementations.</li>
</ul>
{budget_table}

<h2>Comparative software engineering research questions</h2>
<ul>
  <li><strong>RQ1 (Memory interventions)</strong>: Which architectural interventions reduce resident memory while preserving scientific output across alignment, DP phasing, RNA graph assembly, and profile HMM workloads?</li>
  <li><strong>RQ2 (Constrained hardware enablement)</strong>: Can resource-aware execution make established analyses practical on <code>8 GiB</code> and <code>16 GiB</code> hardware, and where do storage or spill limits dominate?</li>
  <li><strong>RQ3 (Cross-domain transferability)</strong>: Which optimizations transfer across structural variants (<code>kd-Sniffles2</code> / <code>LagottoSV</code>), phasing (<code>kd-WhatsHap</code> / <code>ShibaHap</code>), RNA assembly (<code>kr-Trinity</code> / <code>CalicoRNA</code>), protein search (<code>kp-HMMER</code> / <code>OwlHMM</code>), and domain annotation (<code>kp-InterProScan</code> / <code>KestrelDomain</code>)?</li>
</ul>
"""


def build_upstream(patches: list[dict[str, Any]]) -> str:
    rows = []
    for p in patches:
        rows.append([
            f'<code>{esc(p["patch_id"])}</code>',
            esc(p["title"]),
            f'<code>{esc(p["upstream_version"])}</code>',
            f'<code>{esc(p["license_review"])}</code>',
            f'<code>{esc(p["institutional_approval"])}</code>',
            f'<span class="status-pill is-gated">{esc(p["upstream_status"])}</span>',
        ])
    table = render_table(
        "upstream-table-caption",
        "Upstream patch series tracked in kairyu-registry",
        ["Patch ID", "Summary", "Upstream", "License review", "Release status", "Upstream status"],
        rows,
    )
    return f"""
<p class="lead">Official upstream maintainers remain our primary collaboration partners. Patches are prepared as self-contained series with differential tests and zero mandatory Kairyu dependencies.</p>
{table}
"""


def build_contribute() -> str:
    return """
<p class="lead">Researchers and developers can contribute reproducible bug reports, public-dataset benchmarks, Linux portability fixes, and documentation.</p>

<h2>How to submit an issue or pull request</h2>
<ul>
  <li><strong>Protect restricted research data</strong>: Never attach unpublished sequencing reads, BAM/CRAM/VCF/SNF files, credentials, or private host paths.</li>
  <li><strong>Provide complete environment metadata</strong>: Include software version, commit hash, CPU architecture, OS, compiler or Python version, exact command, and expected vs observed output.</li>
  <li><strong>Certify Developer Certificate of Origin (DCO)</strong>: Use <code>git commit -s</code> rather than a copyright-assigning CLA.</li>
  <li><strong>Include differential verification</strong>: Performance PRs must prove parity under the target application's documented scientific contract.</li>
</ul>

<h2>Realistic maintenance expectations</h2>
<p>Kairyu Compute operates as a best-effort research initiative within available capacity and community participation. Maintainers cannot guarantee issue response SLAs, indefinite downstream maintenance, or backports of every upstream release.</p>
"""


def build_governance() -> str:
    return """
<p class="lead">Kairyu Compute operates as an independent open-source computational biology project with upstream-first engineering and explicit differential parity standards.</p>

<h2>Governance and non-endorsement</h2>
<ul>
  <li><strong>Non-commercial research scope</strong>: Describing Kairyu Compute as a non-commercial research initiative states its scientific and engineering purpose; it does not claim incorporation as a registered legal nonprofit entity.</li>
  <li><strong>Open-source licensing and upstream attribution</strong>: Every repository preserves its upstream open-source license and original author notices verbatim.</li>
  <li><strong>Upstream authority and independence</strong>: Original upstream projects remain authoritative for their scientific methods; referencing or deriving from Sniffles2, WhatsHap, Trinity, HMMER, InterProScan, HTSlib, or other tools never implies upstream endorsement.</li>
</ul>
"""


def build_licensing(projects: list[dict[str, Any]]) -> str:
    dep_notes = {
        "kd-sniffles2": (
            'Rust <code>cp311-abi3</code> extension compiled across 57 permissive Cargo crates '
            '(<code>noodles</code>, <code>libdeflater</code>, <code>rayon</code>, <code>memchr</code>, <code>pyo3</code>; MIT, Apache-2.0, BSD, Zlib, ISC, Unicode-3.0) '
            'with zero <code>libhts</code> linkage, plus runtime stock PyPI <code>pysam</code> (MIT), <code>NumPy</code> (BSD-3-Clause), '
            '<code>pyspoa</code> (MIT), <code>edlib</code> (MIT), and <code>psutil</code> (BSD-3-Clause).'
        ),
        "kd-whatshap": (
            'Rust <code>cp311-abi3</code> extension (<code>_rust_core.abi3.so</code>) compiled across 26 permissive Cargo crates '
            '(<code>pyo3</code>, <code>rayon</code>, <code>libdeflater</code>, <code>memchr</code>; MIT, Apache-2.0, Unlicense, Unicode-3.0, Apache-2.0 WITH LLVM-exception) '
            'alongside 6 compiled Cython and C++ extensions with zero <code>libhts</code> linkage, '
            'bundling <code>LICENSE</code> and <code>THIRD_PARTY_NOTICES.md</code> in wheels and sdist while excluding generated <code>.cpp</code> artifacts, '
            'plus 7 runtime packages: <code>pysam</code> (MIT), <code>pyfaidx</code> (BSD-3-Clause), <code>networkx</code> (BSD-3-Clause), '
            '<code>biopython</code> (Biopython License), <code>scipy</code> (BSD-3-Clause core), <code>xopen</code> (MIT), and <code>pulp &gt;= 2, &lt; 4</code> (MIT).'
        ),
        "kd-ragtag": (
            'Rust <code>cp311-abi3</code> extension (<code>kd_ragtag/_rust_core.abi3.so</code>) linking only OS <code>libiconv</code> and <code>libSystem</code> '
            'with zero <code>libhts</code> linkage, bundling upstream MIT <code>LICENSE</code> and <code>THIRD_PARTY_NOTICES.md</code> inside every wheel and sdist, '
            'alongside runtime Python packages (<code>numpy</code>, <code>pysam</code>, <code>intervaltree</code>, <code>networkx</code>).'
        ),
        "kd-truvari": (
            'Rust <code>cp311-abi3</code> extension (<code>kd_truvari/_rust_core.abi3.so</code>) compiled across 20 permissive Cargo crates '
            'linking only OS <code>libiconv</code> and <code>libSystem</code> with zero <code>libhts</code> or <code>libedlib</code> linkage, '
            'bundling MIT <code>LICENSE</code> and <code>THIRD_PARTY_NOTICES.md</code> in wheels and sdist.'
        ),
        "kd-clair3": (
            'BSD-3-Clause <code>libclair3*.so</code> and NEON/SSE2 <code>realigner</code> linking only permissive <code>libhts</code> and OS runtime libraries; '
            'pre-trained neural model weights (<code>*.pt</code> / <code>*.ckpt</code>) remain strictly unbundled and downloaded on demand.'
        ),
    }
    audit_sections = []
    for proj in projects:
        dep_html = dep_notes.get(
            proj["project"],
            f'Licensed under <code>{esc(proj["license"]["spdx"])}</code> with upstream attribution preserved.',
        )
        audit_sections.append(f"""
<h2>{esc(proj["suite"])}: {esc(proj["display_name"])} license audit summary</h2>
<ul>
  <li><strong>CLI &amp; internal codename</strong>: <code>{esc(proj["cli_name"])}</code> (codename <code>{esc(proj["codename"])}</code>; internal taxonomy <code>{esc(proj["animal_group"])}</code>).</li>
  <li><strong>Base license</strong>: <code>{esc(proj["license"]["spdx"])}</code> (verified against {esc(proj["upstream"]["name"])} <code>v{esc(proj["upstream"]["version"])}</code> commit <code>{esc(proj["upstream"]["commit"])}</code>).</li>
  <li><strong>Copyright status</strong>: {esc(proj["license"]["copyright_status"])}</li>
  <li><strong>Key dependencies (<code>{esc(proj["version"]["release_version"])}</code>)</strong>: {dep_html}</li>
</ul>""")
    return f"""
<p class="lead">Kairyu Compute imposes no single organization-wide license. Every repository preserves its upstream project license and third-party notices.</p>

<h2>Per-project license policy and redistribution boundaries</h2>
<ul>
  <li><strong>Preserve upstream permissive and copyleft terms</strong>: Downstream projects inherit their exact upstream license (<code>MIT</code>, <code>BSD</code>, <code>Apache-2.0</code>, <code>GPL-2.0</code>, <code>GPL-3.0</code>, or <code>AGPL-3.0</code>) and retain original author headers verbatim.</li>
  <li><strong>Academically restricted or unlicensed software is never redistributed without permission</strong>: Non-commercial research status does not grant redistribution rights. Tools with academic-only, no-redistribution, or absent repository license terms (such as <code>GeneMark</code> kept strictly external to <code>kd-BRAKER4</code> / <code>KelpieGene</code>, <code>kd-Red</code> / <code>SamoyedMask</code> held pending upstream license clarification, <code>SignalP 6.0</code>, <code>DeepTMHMM</code>, <code>rMATS-turbo</code>, or proprietary DTU plugins in <code>InterProScan</code>) are never bundled or forked publicly without explicit rights-holder authorization.</li>
  <li><strong>No CLA required</strong>: Kairyu Compute avoids copyright-assigning Contributor License Agreements, preferring DCO 1.1 sign-off.</li>
  <li><strong>Binary redistribution audits</strong>: Wheels and source archives must include <code>LICENSE</code> and <code>THIRD_PARTY_NOTICES.md</code> covering linked libraries.</li>
</ul>
{"".join(audit_sections)}
"""


def main() -> int:
    projects, patches = load_registry()
    if DIST_ROOT.exists():
        shutil.rmtree(DIST_ROOT)
    DIST_ROOT.mkdir(parents=True)

    shutil.copytree(SRC_ROOT / "assets", DIST_ROOT / "assets")
    shutil.copytree(SRC_ROOT / "styles", DIST_ROOT / "styles")
    shutil.copytree(SRC_ROOT / "scripts", DIST_ROOT / "scripts")
    (DIST_ROOT / ".nojekyll").write_text("", encoding="utf-8")

    pages = [
        ("/", "index.html", "Home", "Kairyu Compute: non-commercial research initiative developing resource-efficient flavors of scientific software.", "Kairyu Compute (海流)", build_home(projects, patches)),
        ("/about/", "about/index.html", "About", "Three-layer architecture, Kairyu-DNA/RNA/Prot suites with internal Canidae/Felidae/Aves codenames, and ecosystem relationships.", "About Kairyu Compute", build_about()),
        ("/projects/", "projects/index.html", "Projects", "Registry-backed catalog of Kairyu Bio projects and five-flagship roadmap.", "Projects", build_projects(projects)),
        ("/compatibility/", "compatibility/index.html", "Compatibility", "Verified OS and CPU architecture matrix.", "Platform compatibility matrix", build_compatibility(projects)),
        ("/benchmarks/", "benchmarks/index.html", "Benchmarks", "Five evidence classes, resource-performance frontiers, and qualification memory tiers.", "Benchmark methodology and status", build_benchmarks(projects)),
        ("/engineering/", "engineering/index.html", "Engineering", "Development categories, Kairyu Core specification, Two-Consumer Rule, and RQ1-RQ3.", "Engineering methodology", build_engineering()),
        ("/upstream/", "upstream/index.html", "Upstream", "Registry-tracked upstream patch series and submission status.", "Upstream patch registry", build_upstream(patches)),
        ("/contribute/", "contribute/index.html", "Contribute", "Contribution guidelines, DCO sign-off, and research data safety.", "Contribute", build_contribute()),
        ("/governance/", "governance/index.html", "Governance", "Open-source project scope and upstream attribution policy.", "Governance", build_governance()),
        ("/licensing/", "licensing/index.html", "Licensing", "Per-project upstream licensing rules, restricted-software exclusions, and Kairyu Bio audits.", "Licensing and provenance", build_licensing(projects)),
    ]

    for route, rel_path, title, desc, heading, body in pages:
        out_path = DIST_ROOT / rel_path
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(render_layout(route, title, desc, heading, body), encoding="utf-8")

    print(f"Built {len(pages)} pages into {DIST_ROOT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
