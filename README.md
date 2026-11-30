# Fleet Command

Single page app for the City fleet. Open `index.html` through a web server, not by double clicking.

## Run it on your own server

Needs Node 22 or newer. No packages to install.

    node server.js

Open http://localhost:8080. Set `PORT=80` to change the port. Shop data (tech PINs, clock in and out) is stored in `fleet.db` next to the server file. Back that file up.

The Shop page works on GitHub Pages too, but there it saves to the one browser only, because Pages cannot store data. Run `server.js` for the shared version.

Before opening the server beyond the City network, add a login in front of it. PINs are a time clock convenience, not a security control.
