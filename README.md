# X Outreach Agent

An AI-powered Twitter/X DM outreach agent built with [Claude Code](https://claude.ai/claude-code) + browser automation. Define your target persona, customize your DM templates, and let the agent automatically find, evaluate, follow, and message potential leads — all from your terminal.

## What It Does

```
You define a target persona (e.g. "indie founders building SaaS products")
         ↓
Agent searches X for matching profiles
         ↓
Scores each candidate using a 4-signal bio analysis
         ↓
Follows qualified candidates with open DMs
         ↓
Sends personalized 2-part DMs using your templates
         ↓
Respects rate limits with configurable intervals
         ↓
Tracks all outreach in a self-contained HTML dashboard
```

## Architecture

This is a **Claude Code agent** — not a traditional script. It runs inside Claude Code and uses:

- **Claude Code** as the AI orchestrator (reasoning, decisions, conversation flow)
- **Claude in Chrome MCP** for browser automation (navigating X, clicking, typing)
- **CLAUDE.md** as the agent's instruction set (the "brain")
- **config.yaml** for user customization (templates, persona, settings)
- **Python modules** for candidate scoring and tracker generation

### Why Claude Code + Browser?

Twitter/X has no public DM API. Traditional automation tools get detected and banned. This agent uses Claude Code's browser automation to interact with X the way a human would — reading profiles, clicking buttons, typing messages — but with AI-powered decision-making for candidate evaluation.

## Quick Start

### Prerequisites

- [Claude Code](https://claude.ai/claude-code) installed
- [Claude in Chrome](https://chromewebstore.google.com/detail/claude-in-chrome) extension installed
- A Twitter/X account logged in on Chrome
- Python 3.8+ (for the scoring engine and tracker)

### Setup

1. **Clone the repo**
   ```bash
   git clone https://github.com/YOUR_USERNAME/x-outreach-agent.git
   cd x-outreach-agent
   ```

2. **Configure your campaign**
   ```bash
   cp config.example.yaml config.yaml
   ```
   Edit `config.yaml` with your:
   - Target persona keywords
   - DM templates (Template A & B)
   - Product/company info
   - Rate limit settings

3. **Run the agent**
   ```bash
   claude
   # Then type: "Start the DM outreach campaign"
   ```

## Configuration

### `config.yaml`

```yaml
# Your identity (used in DM templates)
sender:
  name: "Your Name"
  title: "Founder of YourProduct"
  product_url: "https://yourproduct.com"

# Target persona for candidate search
target:
  description: "Solo/indie founders actively building software products"
  follower_range: [500, 50000]
  must_have_product: true
  dm_must_be_open: true

# Search queries to find candidates
search_queries:
  - '"just shipped" "my app"'
  - '"bootstrapped to" "MRR"'
  - '"launched" "solo founder"'

# DM Templates (sent as 2 separate messages)
templates:
  A:
    name: "Product-focused"
    use_when: "bio mentions MRR, revenue, funding, bootstrapped, or $ figures"
    message_1: |
      Hey [name] 👋

      [Your personalized opener referencing their product]

      [Your value proposition]

      [Call to action]
    message_2: "Check it out 👉 https://yourproduct.com/landing"

  B:
    name: "Community-focused"  
    use_when: "bio mentions community, users, build in public, indie hacker"
    message_1: |
      Hey [name] 👋

      [Your personalized opener referencing their journey]

      [Your value proposition]

      [Call to action]
    message_2: "Check it out 👉 https://yourproduct.com/community"

# Anti-ban settings
rate_limits:
  interval_seconds: 600      # 10 minutes between DMs
  max_per_stage: 8            # Max DMs before pausing
  pause_between_stages: true  # Wait for manual restart between stages
```

### Candidate Scoring

The agent scores each candidate's bio using 4 signals:

| Signal | What it detects | Examples |
|--------|----------------|----------|
| **A** — Identity | Founder/maker self-identification | "indie founder", "solopreneur", "maker" |
| **B** — Traction | Revenue or growth indicators | "$5K MRR", "paying customers", "build in public" |
| **C** — Funding stance | Bootstrap/self-funded signals | "bootstrapped", "no VC", "self-funded" |
| **D** — Product evidence | Active product building | "shipped", "launched", has website URL |

**Scoring tiers:**
- **3-4 signals** → Qualified (auto-outreach)
- **2 signals** → Maybe (review recommended)
- **1 signal** → Review
- **0 signals** → Discard

### Noise Detection

The agent automatically filters out non-target accounts:
- Podcasts, communities, news accounts
- Agencies, studios, coaching businesses
- VC firms, investment companies
- Accounts with "we are/we're" (organizations, not individuals)
- Very high follower counts without indie signals

## Agent Workflow

### DM Sending Flow

```
1. Search X for candidates matching target persona
2. Visit profile → Check:
   ├── Follower count in range?
   ├── Has identifiable product?
   ├── DMs open? (chat bubble icon visible)
   ├── Not already contacted?
   └── Not in skip list?
3. Follow the account
4. Open DM window
5. Send Message 1 (body text, NO URL)
6. Send Message 2 (URL only — sent separately to avoid link truncation)
7. Wait interval_seconds before next DM
8. After max_per_stage DMs → pause for manual restart
```

### Key Technical Details

**Why split DMs into 2 messages?**
Twitter truncates/garbles URLs when embedded in long messages. Sending the URL as a separate follow-up message ensures it renders correctly with a proper link preview.

**Text injection method:**
```javascript
// Uses execCommand for reliable text insertion
const textarea = document.querySelector('[data-testid="dm-composer-textarea"]');
textarea.focus();
document.execCommand('insertText', false, "Your message here");
```
> `nativeInputValueSetter` causes URL truncation — always use `execCommand`.

**DM open detection:**
- Chat bubble icon (💬) next to "..." on profile → DMs are open
- Gift icon or no bubble → DMs are closed, skip this candidate

## Project Structure

```
x-outreach-agent/
├── CLAUDE.md              # Agent instructions (the "brain")
├── README.md              # This file
├── config.example.yaml    # Template config — copy to config.yaml
├── .gitignore
├── LICENSE
└── src/
    ├── scorer.py          # Bio scoring engine
    ├── noise.py           # Noise/spam account detection
    └── tracker.py         # HTML outreach tracker generator
```

## Outreach Tracker

The included tracker generator creates a self-contained HTML dashboard:

```bash
python src/tracker.py --input candidates.xlsx --output tracker.html
```

Features:
- Sortable/filterable table with all candidates
- Score audit tab showing scoring changes
- Editable status fields (persisted via localStorage)
- CSV export
- Priority ranking algorithm

## Safety & Ethics

- **Rate limiting is mandatory.** The default 10-minute interval exists to protect your account. Don't reduce it.
- **Manual stage gates.** The agent pauses after each batch for your review. This is intentional.
- **No automation of account creation or credential entry.** You must be logged in manually.
- **Respect people's time.** Only reach out to genuinely relevant contacts. Don't spam.
- **This tool is for legitimate outreach** — founder networking, partnership building, user research. Don't use it for spam, scams, or harassment.

## Customization Ideas

- Add more search queries for your niche
- Create additional template variants (C, D, etc.)
- Adjust scoring weights for your use case
- Add LinkedIn or email follow-up workflows
- Build a response tracking system

## Tech Stack

- **Claude Code** — AI orchestration
- **Claude in Chrome MCP** — Browser automation
- **Python** — Scoring engine & tracker
- **YAML** — Configuration
- **HTML/CSS/JS** — Self-contained tracker dashboard

## License

MIT — see [LICENSE](LICENSE) for details.
