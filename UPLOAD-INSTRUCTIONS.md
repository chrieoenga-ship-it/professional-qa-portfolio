# Upload instructions: corrected portfolio for `professional-qa-portfolio`

## What was wrong

On the live site, `assets/css/style.css` and `assets/js/main.js` weren't loading. That's why the menu showed as default blue links and the small document icon in the "CV" button stretched to fill the screen (it looked like a giant logo). The usual cause is files reaching the repository without their folders: for example, individual files dragged into github.com instead of the folders themselves.

## What's fixed

- **The design and scripts are now embedded in every page.** The layout no longer depends on the `assets/css` and `assets/js` folders loading. They stay in the repository as the editable source copies.
- **Every icon has a fixed default size,** so nothing can stretch to full screen again.
- **The deployment script** now fills in your GitHub, repository and LinkedIn links inside every page.
- **Tested under `/professional-qa-portfolio/`:** every page, link and button, at desktop, tablet and mobile widths. The content and design are unchanged.

## Upload (GitHub web page, about 5 minutes)

1. Unzip `professional-qa-portfolio-deploy.zip` on your computer. You'll get the files and folders listed below **directly** (no extra parent folder).
2. **Turn on hidden files** so you can see `.github` and `.nojekyll`. In Windows File Explorer: **View → Show → Hidden items**.
3. Open your repository on github.com → **Add file → Upload files**.
4. Select **everything** inside the unzipped folder (`Ctrl + A`), including `.github`, `.nojekyll`, `assets` and `projects`, and **drag it all into the upload area together**. Dragging the folders, not just the files, keeps the structure intact.
5. Commit message: `Fix styling: embed CSS/JS, fix asset paths`. Choose **Commit directly to the main branch** and click **Commit changes**.
6. Older files with the same names are replaced automatically. Nothing needs deleting.

> If the web page doesn't upload the `.github` folder, it's usually because hidden files weren't shown (step 2). You can also create the file by hand: **Add file → Create new file**, name it `.github/workflows/pages.yml`, and paste in the contents of the same file from the zip.

**Alternative: GitHub Desktop.** Clone your repository, copy all the unzipped contents into the clone folder (replace when asked), then **Commit to main → Push origin**.

## After uploading: check the structure on github.com

The repository's top level must look exactly like this:

```
.github/
assets/
projects/
.nojekyll
404.html
README.md
UPLOAD-INSTRUCTIONS.md
cv.html
index.html
robots.txt
```

And these files must exist (open each folder to check):

```
.github/configure-site.sh
.github/workflows/pages.yml
assets/Chrie_Papi_CV.pdf
assets/css/style.css
assets/js/main.js
assets/og-image.png
projects/qa-test-suite.html
projects/qa-test-suite-report.html
projects/data-validation-dashboard.html
projects/llm-evaluation.html
projects/python-sql-etl.html
projects/tech-ops-runbook.html
projects/workflow-automation.html
projects/qa/   (8 .jpg images)
```

## Deploy and verify

1. **Settings → Pages → Source:** keep **GitHub Actions** if the site is already deploying with it.
2. **Actions** tab: wait for **Deploy portfolio to GitHub Pages** to show a green tick (about 1 minute). If it doesn't start, open it and click **Run workflow**.
3. Open these addresses (replace `<username>`) and check each one:

| Address | You should see |
|---|---|
| `https://<username>.github.io/professional-qa-portfolio/` | Dark homepage, white menu text, small "CV" icon, animated console |
| `…/professional-qa-portfolio/cv.html` | Your CV page |
| `…/professional-qa-portfolio/projects/qa-test-suite.html` | QA case study with evidence images |
| `…/professional-qa-portfolio/assets/Chrie_Papi_CV.pdf` | The CV PDF |
| `…/professional-qa-portfolio/projects/qa/baseline-totals.jpg` | A checkout screenshot |

4. Press **Ctrl + F5** to bypass your browser's cache. GitHub Pages can take a minute or two to show changes.

If a page is still unstyled after a hard refresh, the old files are probably still being served. Check that the Actions run after your upload finished with a green tick.
