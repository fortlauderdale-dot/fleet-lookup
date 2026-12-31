# Fleet Command

Single page app for the City fleet. Open `index.html` through a web server, not by double clicking.

## Run it on your own server

Needs Node 22 or newer. No other packages.

    node server.js adduser "First Last" admin
    node server.js

The first line makes your login and prints a temporary password. Open http://localhost:8080 and sign in. Admins add everyone else under Settings, Logins. Roles are admin, manager, parts and tech. The server blocks changes a role is not allowed to make (see `server/rules.js`).

Set `PORT` to change the port and `HOST` to limit the address it listens on. Put it behind HTTPS before real use (for example Caddy as a reverse proxy, which sends `X-Forwarded-Proto` so the sign in cookie is marked secure).

Everything saved in the app, and the logins, are in `fleet.db` (with `fleet.db-wal` while running). Back it up with `sqlite3 fleet.db ".backup copy.db"`.
