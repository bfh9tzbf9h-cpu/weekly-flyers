# Station Cinema weekly flyer

**[Download the latest flyer (PDF)](output/latest.pdf)** (appears after the first successful run)

Covers Friday to Thursday. Front: all films, an empty yellow banner.
Back: an empty blue banner and descriptions of films that weren't showing the week before.

## Set up (once)
1. Create a public GitHub repository. Choose **Add file**, **Upload files**, and upload every file except `flyer.yml`.
   Then choose **Add file**, **Create new file**, name it `.github/workflows/flyer.yml`, and paste in the contents of `flyer.yml`.
2. In Settings, Pages, set **Source** to **GitHub Actions**.
3. Open the Actions tab, choose **Weekly cinema flyer**, then **Run workflow**.

It then tries every hour from late morning on Monday. Monday's runs refresh the flyer each time.
From Tuesday to Thursday it only tries if there is still no flyer.

## Generate now button
The edit page has a **Generate now** button. The first time, it asks for a GitHub token:
1. Go to https://github.com/settings/personal-access-tokens/new
2. Repository access: **Only select repositories**, and pick this one.
3. Permissions: add **Actions**, set to **Read and write**. Nothing else is needed.
4. Generate it, then paste it into the box. Never put the token in a file in the repository.

It builds the flyer for the next Friday to Thursday. Press Cancel to run it on GitHub instead.

## Edit before downloading
Open `https://YOUR-USERNAME.github.io/YOUR-REPOSITORY/latest.html`
(or download `output/latest.html` and open it in your browser).

- Click text to change it.
- **Undo** and **Redo** step back and forward (Ctrl+Z and Ctrl+Y).
- **Select items** lets you click something to drag, resize, delete, or change its font, bold, italic and colour.
- **Download PDF** saves the edited flyer to your computer's Downloads folder.
- **Print** prints it, or gives a sharper PDF if you choose "Save as PDF".
- **Save my edits** downloads a copy you can reopen. Edits are not saved back to the repository,
  and reloading the page loses anything unsaved.

## Before printing
- Compare the times with the website.
- Read `output/check-before-printing.txt` for missing descriptions.

## Changing things
`config.yaml`: seasonal banner, senior screening day and time, fixes for badly matched films.

## On your own computer
    pip install -r requirements.txt
    playwright install chromium
    python make_flyer.py
