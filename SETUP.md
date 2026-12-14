# Setup (Raspberry Pi)

Phase 1: alerts only. You place trades in E*TRADE yourself. No brokerage code or credentials.
Not financial advice. Research aid only.

**No work systems needed.** Everything here uses public market data plus optional personal accounts. Keep alerts and keys personal (personal Slack or email, personal Anthropic key).

## 1. Pi
1. Flash **Raspberry Pi OS Lite (64-bit)** with Raspberry Pi Imager. In its settings set hostname, user/password, Wi-Fi, **timezone**, and enable **SSH**.
2. `ssh youruser@invest-pi.local`
3. Install tools and check the timezone:
   ```
   sudo apt update && sudo apt full-upgrade -y
   sudo apt install -y python3-venv python3-pip git
   timedatectl
   ```

## 2. Install
From the folder containing this file (unzip it first if needed). Do not copy `.venv/` from another machine.
```
cd ~/invest-assistant
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest -q
.venv/bin/python src/run_daily.py --dry-run
```
Expected: `7 passed`, then a "Daily check" message with no "data error" lines. "0 alert(s)" is normal; what matters is that prices load. Also try `src/run_weekly.py --dry-run`.

Live data has not been verified yet (it was blocked on the machine this was built on), so this is the first real check.

## 3. Personal accounts (pick what you want)
- **Alerts, choose one:** email (personal Gmail/iCloud app password) or Slack (free personal workspace + Incoming Webhook). Never the Apple workspace.
- **AI explanations (optional, currently NOT used):** needs a personal Anthropic API key from console.anthropic.com, billed separately from any Claude chat plan (small prepaid credit). Decision (2026-12-13): skipped to avoid paying. Alerts use plain-text reasons, and `analysis.enabled: false` in `config.yaml` records that choice. To turn it on later, add `ANTHROPIC_API_KEY=...` to `.env` and set `analysis.enabled: true`.

Put secrets in `.env` (gitignored), then `chmod 600 .env`:
```
ANTHROPIC_API_KEY=your-key-here
INVEST_SLACK_WEBHOOK=https://hooks.slack.com/services/...
INVEST_SMTP_HOST=smtp.gmail.com
INVEST_SMTP_USER=you@gmail.com
INVEST_SMTP_PASS=your-app-password
INVEST_EMAIL_TO=you@gmail.com
```
Only include the lines you need. Never commit `.env`.

## 4. Configure
- `config.yaml`: set `notify.channel` to `slack` or `email` (default `stdout`). Set `buy_below` per ticker (all `null` now, so no buy alerts fire until you set prices). Tune `take_profit_pct`, `drop_alert_pct`, `max_position_pct` (25), `stop_loss_pct` (15).
- `holdings.yaml`: record buys so take-profit alerts and P/L work:
  ```
  cash: 500
  positions:
    - ticker: NVDA
      shares: 1
      cost_basis: 120.00
  ```

## 5. Schedule
`crontab -e` (assumes the Pi timezone is Pacific: daily run is just after the 1pm PT close; shift hours otherwise so it lands after 4pm Eastern):
```
30 13 * * 1-5  cd ~/invest-assistant && set -a && . ./.env && set +a && .venv/bin/python src/run_daily.py
0 9 * * 0      cd ~/invest-assistant && set -a && . ./.env && set +a && .venv/bin/python src/run_weekly.py
```
Run each full command by hand once first. To keep a log, append `>> ~/invest-assistant/run.log 2>&1`.

## 6. Verify
- [ ] `pytest` shows 7 passed
- [ ] `run_daily.py --dry-run` loads prices, no "data error"
- [ ] A real alert reaches your personal channel (set `notify.channel`, run without `--dry-run`)
- [ ] Temporarily set a `buy_below` above a current price, confirm the alert fires, then set it back
- [ ] First scheduled cron run arrives at the expected time
- [ ] No `.env` or keys in `git status`

## Alert log (decision journal)
Every real alert (not `--dry-run`) is appended to `state/alert_log.csv`: date, ticker, signal, price, range percentile, sizing, stop, max loss, and the message. One row per signal, and re-running on the same day adds nothing.

- **You fill in `decision` and `notes`** (e.g. "skipped", "waiting for a deeper dip"). The bot never overwrites them.
- **The Sunday job fills in follow-ups:** the price and % change 1, 4, and 12 weeks after each alert (blank until that much time has passed). This shows what a dip did afterwards.
- Remove any test rows (e.g. from the `buy_below: 500` trick) so they don't pollute your results.
- View on the Pi: `column -s, -t < state/alert_log.csv | less -S` (press `q` to quit). Or copy it to your computer and open it in Numbers/Excel/R.
- `state/` is gitignored, so the log stays local to the Pi. Back it up occasionally (`scp` it off).

## Troubleshooting
- **"data error" / "possibly delisted" for every ticker:** Pi can't reach Yahoo, or yfinance is rate-limited or broken (unofficial source). Try `ping -c1 finance.yahoo.com` and `.venv/bin/pip install -U yfinance`. The data layer is one file, `src/data/market.py`; swap it for Alpha Vantage or Financial Modeling Prep if needed.
- **No alerts:** check `notify.channel` and that the matching env var is set. A missing variable prints to the console and notes it on stderr.
- **Cron does nothing:** check `crontab -l`, add the log redirect, use absolute paths.
- **Wrong run time:** `sudo timedatectl set-timezone America/Los_Angeles`.
- **Slack post fails:** webhook is wrong or revoked; recreate it and update `.env`.

## Layout
```
config.yaml        watchlist, thresholds, risk limits, notify channel
holdings.yaml      your positions and cash (manual in Phase 1)
src/signals/       rule-based triggers + position sizing (tested)
src/data/          market data (yfinance, swappable)
src/analysis/      optional Claude-written explanation of fired signals
src/notify/        stdout / Slack / email
src/journal/       alert log CSV + 1/4/12-week follow-ups
src/run_daily.py   daily check      src/run_weekly.py   weekly snapshot
tests/             signal unit tests
```
Rules decide *when* to alert; the AI only explains. AI is not reliably good at predicting prices, so keep a human approving every trade.

## Phase 2 (later)
E*TRADE approve-to-execute: developer keys, OAuth (daily re-auth), preview order, you approve, place order, with a hard dollar cap per order and keys stored only on the Pi. Watch the alerts for a few weeks first.
