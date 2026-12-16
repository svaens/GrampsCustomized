# Gramps Customized

Run Gramps Web on a server with Docker Compose, import a Gramps package, and share the server with an existing Immich installation. Configuration lives in this repository; the official Gramps Web image is used directly. The package, family tree, media, accounts and TLS keys are not committed to Git.

Media placed in `resources/` is available under the relative media path `resources/`. This folder contains personal files and is excluded from Git; back it up separately along with the Docker volumes.

Test your imported tree and media before relying on them, and keep the original package and independent backups.

## Deploy

1. Copy this folder to the server (for example as a ZIP), install Docker with the Compose plugin, and change into the extracted folder.
2. Run `cp .env.example .env`. Edit `.env` if needed. Set `GRAMPS_CERT_DIR` to the absolute server path of the existing certificate directory, containing `server.crt` and `server.key`. The certificate must cover `vanmedia1.fritz.box` and be trusted by your browser. The path is read by Docker on the server. Do not copy private keys into Git or the ZIP.
3. Before starting Gramps, import your package, which must be accessible on the server:

   ```sh
   ./scripts/import-package.sh /path/to/your-family.gpkg
   ```

   The script accepts portable relative media paths. It refuses to overwrite an existing database or media volume and warns when a referenced file is missing from the package. Absolute or parent-relative media paths require fixing in Gramps Desktop and exporting a new package. If an import fails after creating storage, it may leave partial data; investigate before deliberately removing anything. Importing again is not a synchronization mechanism.

4. Start the stack:

   ```sh
   docker compose --profile https up -d
   ```

5. Open `https://vanmedia1.fritz.box:8443/`, create the first administrator account and verify the tree and its media. Do not import the file again in the first-run wizard: the script already imported it.

Change `GRAMPS_BASE_URL` and `GRAMPS_HTTPS_PORT` together if you choose a different host or port. Port 5055 is bound only to server loopback; 8443 is the HTTPS endpoint. The Gramps Web browser importer itself does not support `.gpkg`; the script unpacks it and imports its XML using Gramps inside the image, preserving relative media paths.

## A convenient /gramps URL

Immich's existing Nginx owns ports 80 and 443. Gramps Web does not reliably support a path prefix, so the safe handoff is a redirect: entering `https://vanmedia1.fritz.box/gramps` takes you to the HTTPS endpoint on port 8443. The address bar will show `:8443` afterwards. This needs a change to the **existing Immich** Nginx configuration on the server, inside its HTTPS `server` block, alongside its existing locations:

```nginx
location = /gramps { return 308 https://$host:8443/; }
location = /gramps/ { return 308 https://$host:8443/; }
```

If the Gramps HTTPS port differs, update both lines. Back up the existing configuration, then validate and reload Nginx from the Immich directory:

```sh
docker compose exec nginx nginx -t
docker compose exec nginx nginx -s reload
```

Fix any validation error before reloading. The exact deployed Immich paths and configuration have not been verified over SSH. A separate hostname with a suitable certificate and DNS entry is another option if the visible port is undesirable.

## Maintenance

The upstream image defaults to `latest`; it is not automatically updated. To update, back up first, then run `docker compose --profile https pull` and `docker compose --profile https up -d`. To control upgrades, set `GRAMPS_IMAGE` to a tested upstream version or digest in `.env`. Keep the web and worker on the same image. Back up the Docker volumes, particularly `database`, `media`, `users`, and `secret`, using a consistent stopped-stack backup, and store copies off the server. The ZIP of this repository is not a backup of those volumes. The index and caches can be rebuilt.

Preferences can be versioned in Compose or a configuration file as they are agreed. This starting configuration disables telemetry; it does not presume other personal preferences.

References: [Gramps Web deployment](https://www.grampsweb.org/install_setup/deployment/), [import guidance](https://www.grampsweb.org/administration/import/), and [upstream discussion of path prefixes](https://github.com/gramps-project/gramps-web/discussions/432).
