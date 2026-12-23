# Four-question annotation

How this was written: Claude Code collected the facts from my repositories. The answers to the last three questions were then drafted with an AI assistant from those facts, and I submitted them. The last answer, what I learned from leet-tracker, was written by Claude Code at my request from [pull request 8](https://github.com/joudbitar/leet-tracker/pull/8) and [pull request 9](https://github.com/joudbitar/leet-tracker/pull/9). The "What is this?" lines come from `profile.json` and the README. The same answers are in `profile.json`, where the chatbot reads them.

## TrayPal

**What is this?** Dining analytics tools for university dining teams: every hall's menu with macros, reviews with photos, a suggestion feed, QR stickers on tables that turn a complaint into a post the dining team sees, and a command center for managers. Trinity Dining uses it. Trinity College is the only campus on it. Separately, a survey Joud's team ran at Trinity in May 2026 asked about the campus food itself, not TrayPal, and students scored that food 2.7 out of 5.

**Why this choice?** I went with one AI assistant sharing a single set of tools instead of maintaining two assistants. Having two meant implementing and testing every new feature twice.

**What breaks?** I don't control the menu source, and it sometimes returns incorrect menus that look legitimate. This means Trinity students could end up relying on inaccurate dining information.

**What did I learn?** AI doesn't inherently know the current date, so I had to explicitly provide the campus date to make relative dates work correctly.

## TradePulse

**What is this?** Private client work: a contract and operations platform for a cocoa and coffee trading house, tracking contracts, shipments, documents, invoices, payments and P&L. A Next.js and Supabase Postgres app on Vercel, a self-hosted Python LangGraph agent as the copilot, and a headless-Chromium PDF service. The code belongs to the client.

**Why this choice?** I chose to let AI edits save immediately rather than requiring approval for each action. Constant approvals became repetitive and created dependencies that prevented later actions from running.

**What breaks?** Database updates left multiple versions of the same function, which broke deal duplication. I added a regression test to catch this.

**What did I learn?** An import system can appear to work while failing to recognize existing records correctly. On the test site, it recognized only 164 out of 373 records.

## Doctor sites

**What is this?** A small web agency for medical practices. Two sites in production (nizarbitar.com and souhanasreddine.com), trilingual (English, French, Arabic), built from one template after verified research on each doctor.

**Why this choice?** I kept the websites independent instead of creating a shared package because they were already substantially different from the original template.

**What breaks?** Fixing a bug on one website doesn't automatically fix it on the others. Each fix has to be carried over manually.

**What did I learn?** Mock tests don't always reflect production behavior. The first real sign-up failed because Vercel rejected a field that my mock accepted.

## leet-tracker

**What is this?** A NeetCode-150 tracker that paces you to your interview date.

**Why this choice?** I chose Firebase over Supabase because I had already reached Supabase's free project limit.

**What breaks?** The leaderboard relies on users honestly reporting which problems they've solved, so its accuracy can't be guaranteed.

**What did I learn?** Two good features can cancel each other out. I built a game where you guess a problem's pattern before opening it, then grouped the plan by pattern. The heading gave away the answer, so I removed the game.

## cut-coach

**What is this?** The app he ran his diet with until December 2026: meal logging, weight trends, and training pushed to his Garmin watch. Next.js and Supabase.

**Why this choice?** I used my existing Claude subscription to calculate macros instead of paying for an API call every time I logged a meal.

**What breaks?** Macros remain missing until a Claude session runs, and the body-fat calculation isn't designed for female users.

**What did I learn?** Testing uploads with small images doesn't reflect real phone usage. Actual phone photos exceeded my 1 MB upload limit.

## wakeman

**What is this?** An on-demand local dev-server proxy: every project gets a permanent .localhost URL that starts its dev server on request and stops it when idle.

**Why this choice?** I consolidated three installation methods into a single command to make setup simpler.

**What breaks?** Multiple simultaneous requests to a sleeping project could start multiple instances of the same server. This has since been fixed.

**What did I learn?** Passing network tests doesn't mean something will work on a real machine, especially when the tests don't use the actual port.

## Chatbot (`chatbot.py`, `tools/`, `api/chat.py`, `public/ask/`)

**What is this?** The assistant behind the question block on joudbitar.com. It answers whether we should work together from `profile.json`, `resume.json` and my public GitHub commits, and says so when they don't cover something. It does not remember earlier questions, and it cannot send me a message by itself.

**Why this choice?** I chose MiMo over Sonnet because both scored 20/20 on my tests, but MiMo was significantly cheaper.

**What breaks?** The rate limiter resets when the server restarts, making the API key's credit limit the actual spending cap.

**What did I learn?** Passing 28 tests didn't guarantee that the chatbot understood different ways of expressing the same request. A casual greeting request failed in production because my tests only covered polite phrasing.

## Test set (`adversarial/`)

**What is this?** Trap questions written to make the chatbot say something false about me, with checks in plain code and recorded results, failures included. It does not prove that an answer it has not seen is true.

**Why this choice?** I used deterministic code to evaluate responses rather than having another AI judge them.

**What breaks?** The checks rely on particular phrases, so fabricated claims can pass if they're worded differently.

**What did I learn?** Manually reviewing 60 responses revealed 11 false passes. One example was the chatbot offering to message me when it didn't have that capability.
