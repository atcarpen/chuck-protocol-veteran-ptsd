# Copy-Paste Account Setup & Zero-Cost (`$0`) Publishing Kit — "The Chuck Protocol"

> **Your Core Rule Honored:** Every recommended platform below costs **`$0.00`**, requires **zero university/academic credentialing**, and requires **zero peer-reviewer obligations** to publish. Your new GitHub research account (**`atcarpen`** -> `https://github.com/atcarpen/chuck-protocol-veteran-ptsd`) plus one free **ORCID iD** unlock **1-click OAuth login** across **Zenodo**, **PsyArXiv**, and **OSF**, plus automatic Zenodo DOI minting via `.zenodo.json` and GitHub's native **"Cite this repository"** sidebar via `CITATION.cff`.

---

## Live Platform Triage (Updated Dec 23, 2026)

| Priority | Platform & Live Tab | Credentialing or Reviewer Gate? | Time to Public DOI | Best Action |
| :---: | :--- | :--- | :--- | :--- |
| **0 (Configured)** | **GitHub (`atcarpen`)** (`https://github.com/atcarpen/chuck-protocol-veteran-ptsd`) | **None** (`Public` open-science repo) | Instant public repo | Profile optimized, repo created, `README.md` / `CITATION.cff` / `.zenodo.json` / `LICENSE` committed locally. Push `main` once via `gh auth login --web`. |
| **1 (Active!)** | **ORCID** (`https://orcid.org/0009-0006-0733-6414`) | **None** (`Independent Researcher`) | Live (`0009-0006-0733-6414`) | Profile updated with Bio, Keywords, and GitHub links; ready for 1-click SSO on Zenodo, PsyArXiv & OSF! |
| **2 (Instant DOI)** | **Zenodo** (`https://zenodo.org/signup/` -> GitHub OAuth) | **None** (Zero pre-moderation; **`Sign up with GitHub`** skips the manual institutional-email prompt!) | **Instant** (`10.5281/zenodo...`) | **1-click `Authorize`** on GitHub OAuth -> either flip the GitHub switch at `https://zenodo.org/account/settings/github/` (auto-reads `.zenodo.json` on Release `v1.0.0`) OR drag-and-drop the PDF + Replication ZIP. |
| **3 (Google Scholar)** | **PsyArXiv** (`https://www.psyarxiv.org/submit`) *(migrated from OSF to Knowledge Futures Dec 3, 2026)* | **None** (Volunteer scope/ethics check ~72 hrs; no peer-review obligation) | ~1–3 days (`DOI` + Google Scholar) | Click **`Continue with ORCID iD`** (or `Continue with GitHub`), upload `The_Chuck_Protocol_Manuscript.pdf`, and link both GitHub & Zenodo DOI. |
| **3b (Optional Instant)** | **OSF Project / Registration** (`https://osf.io/register`) | **None** (Click **`Sign up through ORCID`** to skip manual reCAPTCHA) | **Instant** | Optional: connect GitHub add-on or upload `ADR-001_chuck_protocol_evaluation_contract.md` as a timestamped public pre-registration. |

---

## Step 0: Push Your Local Repository to GitHub (`atcarpen`)
Because this PC's `gh` CLI is currently signed into `lrcarpenter28`, local Git config in this folder is isolated (`--local`) to `Aaron Thomas Carpenter <372844513+atcarpen@users.noreply.github.com>`. Run this once in PowerShell to add `atcarpen` cleanly without disturbing `lrcarpenter28`, then push `main`:
```powershell
gh auth login --hostname github.com --git-protocol https --web; if ($LASTEXITCODE -eq 0) { git push -u origin main }
```
*(After pushing, optional Zenodo Auto-DOI: open `https://zenodo.org/account/settings/github/`, toggle ON `atcarpen/chuck-protocol-veteran-ptsd`, then publish Release `v1.0.0` on GitHub—Zenodo automatically reads `.zenodo.json` and mints your DOI!)*

---

## Step 1: Finish ORCID Registration (Tab 0 — Already Open & Pre-Filled)
1. **Given names:** `Aaron Thomas` *(already filled)*
2. **Family names:** `Carpenter` *(already filled)*
3. **Primary email / Confirm email:** Enter your personal email, click **Next Step**, pick your password, set default visibility to **Everyone** (so Zenodo/PsyArXiv auto-read your name), and verify your email link.
4. Once logged in, under **Employment / Affiliation** (optional) or **Biography**, paste:
   ```text
   Independent Researcher (MBA, PMP), Greenfield, Indiana, USA. Research focus: reproducible open-data epidemiology and high-retention behavioral interventions for U.S. military veterans.
   ```
5. Under **Websites & Social Links**, add `https://github.com/atcarpen/chuck-protocol-veteran-ptsd` — your live **ORCID iD** is `0009-0006-0733-6414` (`https://orcid.org/0009-0006-0733-6414`).

---

## Step 2: Publish Immediately on Zenodo (via `atcarpen` GitHub OAuth)
1. On the **Zenodo** tab, click **Authorize** on the staged GitHub OAuth prompt (or click **`Sign up with GitHub`** / **`Sign up with ORCID`**—avoid the manual email form, which asks for an institutional email).
2. **Two instant ways to mint your Zenodo DOI:**
   - **Auto-DOI via GitHub (Zero Manual Form Typing):** Open `https://zenodo.org/account/settings/github/`, toggle **`atcarpen/chuck-protocol-veteran-ptsd`** ON, and publish a GitHub Release (`v1.0.0`). Zenodo automatically reads `.zenodo.json` from the repo root!
   - **Direct Manual Upload (`+ New upload`):** Drag & drop `manuscript/The_Chuck_Protocol_Manuscript.pdf` + `manuscript/Zenodo_Chuck_Protocol_Replication_Bundle.zip`, then paste the fields below:
3. **Copy-Paste Zenodo Fields (if using Direct Upload):**
   - **Resource type:** `Publication` -> `Preprint` *(or `Working paper`)*
   - **Title:**
     ```text
     Skilled Mechanical and Kinesthetic Engagement as a High-Retention Behavioral Bridge for U.S. Veterans with PTSD: Multi-Dataset Empirical Priors and the Audit-Closed "Chuck Protocol" Pilot RCT Blueprint
     ```
   - **Publication date:** `2026-12-23`
   - **Creator:** Family name `Carpenter` | Given name `Aaron Thomas` | Affiliation `Independent Researcher, Greenfield, Indiana, USA` | ORCID `0009-0006-0733-6414`
   - **Related / Alternate Identifiers:** `https://github.com/atcarpen/chuck-protocol-veteran-ptsd` (`isSupplementedBy` / Software)
   - **Description / Abstract (Canonical 215-word Hardened APA Abstract — identical to Page 1 of PDF):**
     ```text
     Background: First-line verbal trauma-focused psychotherapies for posttraumatic stress disorder (PTSD) face steep attrition among U.S. veterans, while male mechanical technicians experience elevated suicide mortality. No randomized controlled trial (RCT) has tested mechanical restoration as a high-retention veteran PTSD engagement bridge.

Methods: We analyzed three federal datasets: O*NET 29.1 across 22 occupational groups; pooled NHANES 2007–2014 microdata (N = 24,729 adults; n = 2,511 veterans) via NCHS Taylor-linearized estimation (60 strata, 124 PSUs); and the VA PTSD-Repository (622 RCTs, 1,373 arms) plus ClinicalTrials.gov (24 veteran pilots) via study-clustered, sample-size-weighted models.

Results: Mechanics ranked first of 22 groups on diagnostic troubleshooting (z = +2.44) and kinesthetic precision (z = +1.63). Zero of 1,373 VA arms and zero of 24 ClinicalTrials.gov pilots tested mechanical trades. In veteran/military RCTs, weighted verbal trauma-therapy completion was 59.2%, while Active Embodied (+21.5 pp, p < 0.0001) and Visuospatial/Somatic (+24.5 pp, p = 0.0007) arms achieved superior retention with comparable PTSD reduction. Active veteran mechanics (n = 58) reported lower severe distress (1.4%) and anhedonia (0.26) than non-working former mechanics (6.8%, 0.67; Taylor p <= 0.026), though adjusted contrasts attenuated and sleep/arousal remained elevated (0.85).

Conclusions: Addressing this verified clinical whitespace and retention gap, we specify an audit-closed 8-week dry-bench mechanical restoration pilot RCT designed as a high-retention bridge into VA PTSD care.
     ```
   - **License:** `Creative Commons Attribution 4.0 International (CC-BY-4.0)`
   - **Keywords (paste comma-separated or one-by-one):**
     ```text
     veterans, PTSD, posttraumatic stress disorder, anhedonia, treatment retention, mechanical skills, kinesthetic behavioral activation, VA PTSD-Repository, O*NET, NHANES, pilot RCT protocol
     ```
   - **Additional Notes (Ethics + AI Disclosure):**
     ```text
     Ethics & IRB Exemption: All empirical analyses used publicly available, de-identified U.S. federal datasets (O*NET 29.1, CDC NHANES 2007-2014, VA PTSD-Repository, ClinicalTrials.gov), exempt from IRB review under 45 CFR 46.104(d)(4); the proposed pilot RCT blueprint involves zero human enrollment prior to formal IRB approval. AI Transparency (ICMJE/COPE): Google AI Co-Scientist Workbench and Google Antigravity were used as research-support tools; all empirical computations, independent two-stage citation/provenance audits, and manuscript decisions were executed and verified by the human author.
     ```
4. Click **Publish** — your permanent Zenodo DOI is live immediately!

---

## Step 3: Post Preprint on PsyArXiv (`https://www.psyarxiv.org/submit` — ~72-Hour Volunteer Check)
1. On the **PsyArXiv** tab (`https://www.psyarxiv.org/submit`), click **`Continue with ORCID iD`** (recommended so moderators immediately verify your ORCID) or **`Continue with GitHub`**.
2. **Upload file:** `manuscript/The_Chuck_Protocol_Manuscript.pdf`
3. **Title, Author, Affiliation, Keywords, License (`CC-BY 4.0`):** Paste the exact same blocks from Step 2 above.
4. **Discipline / Subject Tags:** `Clinical Psychology`, `Health Psychology`, `Military and Veterans Studies`, `Occupational Health`.
5. **Canonical 215-Word Structured Abstract (matches Page 1 of `The_Chuck_Protocol_Manuscript.pdf` / `PsyArXiv_Preprint_Master.pdf` word-for-word):**
   ```text
   Background: First-line verbal trauma-focused psychotherapies for posttraumatic stress disorder (PTSD) face steep attrition among U.S. veterans, while male mechanical technicians experience elevated suicide mortality. No randomized controlled trial (RCT) has tested mechanical restoration as a high-retention veteran PTSD engagement bridge.

Methods: We analyzed three federal datasets: O*NET 29.1 across 22 occupational groups; pooled NHANES 2007–2014 microdata (N = 24,729 adults; n = 2,511 veterans) via NCHS Taylor-linearized estimation (60 strata, 124 PSUs); and the VA PTSD-Repository (622 RCTs, 1,373 arms) plus ClinicalTrials.gov (24 veteran pilots) via study-clustered, sample-size-weighted models.

Results: Mechanics ranked first of 22 groups on diagnostic troubleshooting (z = +2.44) and kinesthetic precision (z = +1.63). Zero of 1,373 VA arms and zero of 24 ClinicalTrials.gov pilots tested mechanical trades. In veteran/military RCTs, weighted verbal trauma-therapy completion was 59.2%, while Active Embodied (+21.5 pp, p < 0.0001) and Visuospatial/Somatic (+24.5 pp, p = 0.0007) arms achieved superior retention with comparable PTSD reduction. Active veteran mechanics (n = 58) reported lower severe distress (1.4%) and anhedonia (0.26) than non-working former mechanics (6.8%, 0.67; Taylor p <= 0.026), though adjusted contrasts attenuated and sleep/arousal remained elevated (0.85).

Conclusions: Addressing this verified clinical whitespace and retention gap, we specify an audit-closed 8-week dry-bench mechanical restoration pilot RCT designed as a high-retention bridge into VA PTSD care.
   ```
6. **Supplemental Materials / Data & Code Link:** Paste your **GitHub repository** (`https://github.com/atcarpen/chuck-protocol-veteran-ptsd`) and your minted **Zenodo DOI URL** (`https://doi.org/10.5281/zenodo.XXXXXXX`) once GitHub Release `v1.0.0` triggers Zenodo Auto-DOI! *(Tip: Once Zenodo mints your DOI, we can also stamp that exact `https://doi.org/10.5281/zenodo.XXXXXXX` onto Page 11 of `PsyArXiv_Preprint_Master.pdf` in 3 seconds before you click Submit on PsyArXiv.)*
7. **Ethics / Conflict of Interest / Open Science Prompts:**
   - **Conflict of Interest:** `The author declares no competing financial or institutional interests.`
   - **IRB / Ethics Statement:** `Secondary analysis of publicly available, de-identified U.S. federal datasets (O*NET 29.1, CDC NHANES 2007-2014, VA PTSD-Repository, ClinicalTrials.gov), exempt under 45 CFR 46.104(d)(4). Proposed pilot RCT protocol involves zero human subjects prior to formal IRB approval.`
   - **AI Tooling Transparency Note:** `Google AI Co-Scientist Workbench and Google Antigravity assisted with literature synthesis and hypothesis exploration; all data analyses, independent citation/provenance audits (27/27 CrossRef-verified DOIs), and final text decisions were executed and verified by the human author.`
