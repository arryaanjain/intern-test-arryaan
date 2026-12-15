# Production Infrastructure Setup (`blackwing.tech`)

Target server directory: `/var/www/blackwing.tech/production/intern-test-arryaan`
- **UI domain:** `adam.blackwing.tech` -> `/var/www/blackwing.tech/production/intern-test-arryaan/ui/dist`
- **API domain:** `adam-api.blackwing.tech` -> `http://127.0.0.1:8000` (managed by `adam-api.service`)

---

## 1. Prepare Backend (`api/`)

```bash
cd /var/www/blackwing.tech/production/intern-test-arryaan/api
cp .env.example .env
# Edit .env: set CORS_ORIGINS=https://adam.blackwing.tech
# Optional Gemini mode: set ASSISTANT_MODE=gemini and GEMINI_API_KEY=...
./venv/bin/pip install -r requirements.txt
```

## 2. Build Frontend (`ui/dist`)

```bash
cd /var/www/blackwing.tech/production/intern-test-arryaan/ui
cat <<'EOF' > .env.production
VITE_API_URL=https://adam-api.blackwing.tech
EOF
npm ci
npm run build
```

Ensure Nginx (`www-data`) can traverse and read `/var/www/blackwing.tech/production/intern-test-arryaan`:

```bash
sudo chown -R www-data:www-data /var/www/blackwing.tech/production/intern-test-arryaan
```

## 3. Install & Start systemd Service (`adam-api.service`)

```bash
sudo cp /var/www/blackwing.tech/production/intern-test-arryaan/infra/systemd/adam-api.service /etc/systemd/system/adam-api.service
sudo systemctl daemon-reload
sudo systemctl enable --now adam-api
sudo systemctl status adam-api
```

Useful systemd commands:

```bash
# Restart after code or .env changes
sudo systemctl restart adam-api

# Stop / disable service
sudo systemctl stop adam-api
sudo systemctl disable adam-api

# Tail live logs
sudo journalctl -u adam-api -f
```

## 4. Configure Nginx & TLS (`adam.blackwing.tech` & `adam-api.blackwing.tech`)

```bash
sudo cp /var/www/blackwing.tech/production/intern-test-arryaan/infra/nginx/adam.blackwing.tech.conf /etc/nginx/sites-available/adam.blackwing.tech
sudo cp /var/www/blackwing.tech/production/intern-test-arryaan/infra/nginx/adam-api.blackwing.tech.conf /etc/nginx/sites-available/adam-api.blackwing.tech

sudo ln -sf /etc/nginx/sites-available/adam.blackwing.tech /etc/nginx/sites-enabled/adam.blackwing.tech
sudo ln -sf /etc/nginx/sites-available/adam-api.blackwing.tech /etc/nginx/sites-enabled/adam-api.blackwing.tech

sudo nginx -t
sudo systemctl reload nginx
```

Enable HTTPS with Certbot (adds TLS certs and HTTP->HTTPS redirects automatically):

```bash
sudo certbot --nginx -d adam.blackwing.tech -d adam-api.blackwing.tech
```

Verify live endpoints:

```bash
curl -fsS https://adam-api.blackwing.tech/health
curl -fsSI https://adam.blackwing.tech
```
