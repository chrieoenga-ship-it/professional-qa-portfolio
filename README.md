# Chrie Papi · Professional portfolio

Personal portfolio website for **Chrie Papi**: Systems & Technical Operations · Data · AI/ML Testing.

A static, dependency-free website (HTML, CSS, JavaScript), deployed with GitHub Pages.

## Structure

```
.
├── index.html                     Homepage: hero, focus areas, projects, process, about, skills, education, contact
├── cv.html                        Web version of the CV + PDF download
├── 404.html                       Not-found page
├── projects/
│   ├── qa-test-suite.html         Project 01: completed QA case study
│   ├── qa-test-suite-report.html  Project 01: full QA summary report
│   ├── qa/                        Project 01: evidence images
│   └── *.html                     Projects 02–06 (planned)
├── assets/
│   ├── css/style.css              All styles (colours and fonts are variables at the top)
│   ├── js/main.js                 Animations, filters, menu, contact links (PROFILE settings at the top)
│   ├── og-image.png               Social preview image (LinkedIn, etc.)
│   └── Chrie_Papi_CV.pdf          Downloadable CV
├── .github/
│   ├── workflows/pages.yml        GitHub Pages deployment
│   └── configure-site.sh          Fills in account-specific links at deploy time
├── .nojekyll
└── robots.txt
```

## Deployment (GitHub Pages)

1. The repository is **`professional-qa-portfolio`**, so the site's address will be `https://<your-username>.github.io/professional-qa-portfolio/`. GitHub Pages on the free plan needs the repository to be **public**, so deployment waits until you approve going public.
2. Upload these files to the repository's `main` branch.
3. In the repository: **Settings → Pages → Build and deployment → Source: GitHub Actions**.
4. Optional: **Settings → Secrets and variables → Actions → Variables**: add `LINKEDIN_URL` (your LinkedIn profile URL) and, only if the QA repository is renamed, `QA_REPO_NAME` (default `qa-saucedemo-project`).
5. Push, or re-run the workflow. The **Deploy portfolio to GitHub Pages** action publishes the site in about a minute.

At deploy time, `configure-site.sh` fills in your GitHub profile link, the QA repository link, the LinkedIn link (if set) and the absolute social-preview image URL. The source therefore never contains placeholders, and the contact rows for GitHub and LinkedIn appear automatically once they have a link.

## Run locally

```bash
python3 -m http.server 8000      # then open http://localhost:8000
```

## Common edits

| What | Where |
|---|---|
| Colours and fonts | `assets/css/style.css` → `:root` variables |
| Contact links (by hand) | `assets/js/main.js` → `PROFILE` at the top |
| A project's status on its card | `index.html` (or the generator) → `status: planned` / `state done` |
| Downloadable CV | Replace `assets/Chrie_Papi_CV.pdf`, keeping the same name |

## Content principles

All personal information comes from the CV. The email address is assembled in the browser so it isn't plain text in the page source, and location is not shown. Projects are marked **planned** until they're carried out. Project 01 states plainly which work was done by the AI agent (Claude) and which by Chrie.
