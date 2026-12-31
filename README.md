# Station Cinema weekly flyer

Prints on A5.

Open the flyer page (`latest.html`, see below), log in, then tap **Download PDF**.

Covers Friday to Thursday. Front: all films, then a yellow box listing that week's events and senior screenings.
Back: film descriptions, newest on the website first, as many as fit, then posters for new films (left) and new events (right).
It is always two sides.

## Set up (once)
1. Create a public GitHub repository. Choose **Add file**, **Upload files**, and upload every file except `flyer.yml`.
   Then choose **Add file**, **Create new file**, name it `.github/workflows/flyer.yml`, and paste in the contents of `flyer.yml`.
2. In Settings, Pages, set **Source** to **GitHub Actions**.
3. Open the Actions tab, choose **Weekly cinema flyer**, then **Run workflow**.

It then tries every hour from late morning on Monday. Monday's runs refresh the flyer each time.
From Tuesday to Thursday it only tries if there is still no flyer.

## Edit before downloading
Open `https://YOUR-USERNAME.github.io/YOUR-REPOSITORY/latest.html`
(or download `output/latest.html` and open it in your browser).

The login username is `admin`. The password is the `FLYER_PASSWORD` secret (Settings, Secrets and variables, Actions).
Without that secret the flyer is published with no login.

- Click text to change it.
- **Undo** and **Redo** step back and forward (Ctrl+Z and Ctrl+Y).
- **Select items** lets you click something to drag, resize, delete, or change its font, bold, italic and colour.
- **Snap** lines items up with each other and the page when they are close. Turn it off, or hold Alt, to place freely.
- **Grid** shows a 5 mm grid to line things up on (never printed). Arrow keys nudge the chosen item.
- **+ Text box** adds your own text to the page you're looking at.
- **Poster title** replaces a film's name with the title from a poster you upload. Drag a box round the title.
  Background removal works best on plain backgrounds; adjust **Strength**, or untick it to keep the box as it is.
- **Download PDF** saves the edited flyer to your computer's Downloads folder.
- **Print** prints it, or gives a sharper PDF if you choose "Save as PDF".
- **Save my edits** downloads a copy you can reopen. Edits are not saved back to the repository,
  and reloading the page loses anything unsaved.

## Title logos
Add a free TMDB API key under Settings, Secrets and variables, Actions, **New repository secret**,
named `TMDB_API_KEY`. Never put the key in a file here. Films without a logo print their name as text.
This product uses the TMDB API but is not endorsed or certified by TMDB.

## Before printing
- Compare the times with the website.
- Read `output/check-before-printing.txt` for missing descriptions.

## Changing things
`config.yaml`: seasonal banner, senior screening day and time, seasonal text.

## On your own computer
    pip install -r requirements.txt
    playwright install chromium
    python make_flyer.py
