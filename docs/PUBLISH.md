# Publish the website

The website needs a host that can run Python. GitHub Pages cannot do this. Choose one of these free
hosts. Both need an account in your own name.

| Host | Work | Saved data |
| --- | --- | --- |
| Render | A few clicks | Resets to the sample data when the site restarts or sleeps |
| PythonAnywhere | About ten minutes | Kept |

## Render

1. Log in to [Render](https://dashboard.render.com) with the GitHub account that owns this repository.
2. Choose **New**, then **Blueprint**, and select `SW-Parking-System`. Render reads its settings from
   `render.yaml`.
3. Confirm, and wait until the service is live. Render shows its public address, which ends in
   `.onrender.com`.

The free plan puts the site to sleep after 15 minutes without visitors. The next visit then takes about
a minute, so open the link shortly before a presentation.

## PythonAnywhere

The address looks like `https://YOURNAME.pythonanywhere.com`.

1. Create a free **Beginner** account and log in. Below, replace `YOURNAME` with your username.
2. Open **Consoles**, start a **Bash** console and run:
   ```
   git clone https://github.com/RarorPro/SW-Parking-System.git
   python3.13 -m venv parking-venv
   parking-venv/bin/pip install -r SW-Parking-System/requirements-web.txt
   ```
   If `python3.13` is not found, use the newest version offered, 3.11 or later.
3. Open **Web**, choose **Add a new web app**, then **Manual configuration**, and pick the same Python
   version.
4. On the **Web** page, set **Virtualenv** to `/home/YOURNAME/parking-venv`.
5. Click the **WSGI configuration file** link, delete everything in it, and paste:
   ```python
   import sys

   sys.path.insert(0, "/home/YOURNAME/SW-Parking-System")
   from wsgi import application
   ```
6. Save the file, go back to **Web**, turn on **Force HTTPS** and click **Reload**.
7. Open your address. The login page should appear.

## Before you share the address

The sample data includes an administrator whose password is in this repository. Anyone can log in with
it, which is fine for a demonstration. Do not enter real personal details. For real use, log in as the
administrator and the guard and change both passwords under **My account**.

## Update the site later

On Render, push to GitHub. On PythonAnywhere, open a Bash console, run `cd SW-Parking-System && git pull`, then click **Reload** on the **Web** page.
