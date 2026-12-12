# Sleep Tracker

The app stores sleep logs in Supabase, so they persist when the app restarts.
Use **Download backup CSV** on the dashboard to save a copy to your computer.
The home page is a deep-sea expedition hub with the Daily Dive score and quick
links to every tracker.

## Set up Supabase

1. Create a Supabase project.
2. In its SQL Editor, run the contents of `supabase_setup.sql`.
3. Copy the project URL and its `service_role` secret key from the API settings.
   Keep the secret key private; do not commit it to GitHub.

If you already created the `sleep_logs` table using an earlier version of this
app, run `supabase_migration_v2.sql` once in the SQL Editor before restarting
the app. It preserves prior logs, marks their scores as earlier scores, and
allows the new diary fields.

To add the optional energy check-ins to an existing project, run
`supabase_migration_v3.sql` once in the SQL Editor. Energy ratings are stored
as timestamped 1-100 snapshots in UTC and displayed in Riverside, California
time. The curve is a subjective self-report, not an objective measurement or
medical assessment.

To add the gym tracker to an existing project, run `supabase_migration_v4.sql`
once in the SQL Editor. The app then shows a **Gym Tracker** page in Streamlit's
navigation, with your six-day split, customizable exercises, set logging,
estimated 1RM trends, personal records, recent history, and a CSV backup.
Weights are tracked separately in lb or kg and are not converted between units.

To add the skincare routine tracker to an existing project, run
`supabase_migration_v5.sql` once in the Supabase SQL Editor. The app then shows
a **Skincare** page where you can create morning and evening product lists,
check off daily use, review recent history, and download a CSV backup.

To enable the **AI Wellness Bot**, add an OpenAI API key to Streamlit secrets:

```toml
[openai]
api_key = "your-openai-api-key"
```

The bot sends up to 50 recent records from each configured wellness tracker to
OpenAI when you ask a question. It does not need another Supabase migration.

To enable saved goals and entry editing/deletion, run
`supabase_migration_v6.sql` once in the Supabase SQL Editor. The app then adds
a **Daily Overview** page with goal settings, streaks, and cautious
cross-tracker pattern notes.

To add the **Dental Health** tracker to an existing project, run
`supabase_migration_v7.sql` once in the Supabase SQL Editor. It adds one-tap
brushing and between-teeth cleaning logs, personal in-app reminders and cues,
and 7/30-day progress. Streamlit reminders are shown when the app is open; they
are not push notifications and do not run while the app is closed. Dental-health
logs are not sent to the AI Wellness Bot.

To enable workout draft autosave, run `supabase_migration_v8.sql` once in the
Supabase SQL Editor. The Gym Tracker then saves changes to the current workout
as a draft and restores it if the app session is interrupted. Use **Save
workout** to add the draft to workout history.

To add the **Steps** tracker, run `supabase_migration_v9.sql` once in the
Supabase SQL Editor. The app then adds a Steps page for daily counts and shows
today's total against your editable step goal in Daily Overview.

To add the **Supplements** and **Nutrition** pages, run
`supabase_migration_v10.sql` once in the Supabase SQL Editor. Supplements lets
you maintain a list and log doses taken each day. Nutrition parses pasted
MyFitnessPal daily totals for calories, protein, carbs, and fat, then displays
them in Daily Overview. The pasted text itself is not stored.

To add the **Goals** page, run `supabase_migration_v11.sql` once in the
Supabase SQL Editor. Goals can have notes and an optional target date; marking
one complete keeps it in completed history, where it can be reopened or deleted.

To add the **Weekly Planner**, run `supabase_migration_v12.sql` once in the
Supabase SQL Editor. It starts with Push A, Pull A, Leg A, Push B, Pull B,
Leg B, and Rest, and lets you change any day. The planner shows logged and
remaining items for your trackers and goals for each day of the selected week.

For existing Supabase projects, run `supabase_migration_v13.sql` once to persist
the **Rare Treasure** seven-day streak achievement across app sessions. Fresh
projects get the table from `supabase_setup.sql`.
Daily Overview also includes a last-seven-days activity summary and a ZIP
backup of configured app tables. The backup contains private wellness data;
store it securely. It includes a manifest listing optional tables that are not
configured. The archive is download-only; restoring is manual through the
Supabase SQL Editor or API, in foreign-key dependency order.

The app's **Daily Dive** appears above each page and shows seven habit
checkpoints. Each checkpoint is worth up to 100 points, and each point moves
the diver 10 m, for a perfect 700-point, 7,000 m dive. Tier milestones use
the thresholds Plankton (10%), Too Clever (15%), Schooler (30%), Rare (60%),
Deep Cut (85%), and One in a Krillion (100%). This is a consistency score,
not a medical assessment or a measure of health potential; it does not rank
health answers by rarity.

The ocean-dark interface is configured in `.streamlit/config.toml`. The Daily
Dive and theme use existing data and do not require another Supabase migration.
The home-page waves move subtly (and stop when reduced motion is preferred),
while the ocean background deepens with the Daily Dive score. Daily Overview
unlocks a Rare Treasure badge when any existing sleep, gym, or skincare streak
reaches seven consecutive days; the badge is saved after migration v13.

## About the sleep score

The score is a transparent diary-based estimate for adults. It uses sleep
duration (35 points), sleep efficiency (30), time to fall asleep (15), and
your 1-10 restedness rating (20). The duration target is at least 7 hours;
efficiency earns full points at 85% and none below 60%; falling asleep within
20 minutes earns full latency points, which taper to zero at 60 minutes.
Caffeine, screen time, stress, and mood are saved as context rather than
automatic penalties. The score is not a diagnosis or a clinical sleep
measurement; diary entries cannot measure REM or deep sleep. The seven-hour
duration threshold is the adult minimum in CDC guidance for ages 18-60; CDC
guidance for ages 61-64 is 7-9 hours
([CDC sleep recommendations](https://www.cdc.gov/sleep/about/index.html)).

## Run locally

Install the requirements:

```bash
python -m pip install -r requirements.txt
```

Create `.streamlit/secrets.toml` with your own app password and Supabase
credentials:

```toml
[app]
password = "choose-a-long-private-password"

[supabase]
url = "https://your-project.supabase.co"
key = "your-service-role-secret-key"
```

Then start the app:

```bash
streamlit run app.py
```

## Deploy online

Push this repository to GitHub and deploy it with Streamlit Community Cloud.
In the app's **Settings → Secrets**, add the same TOML values shown above.
The app asks for the password in `[app]` before displaying sleep records.
Keep both the app password and Supabase key private.

## Use it on your phone

This is a mobile-friendly web app, not a native iOS or Android app. After
deploying it online, open its URL on your phone and use the browser's
**Add to Home Screen** option to create a home-screen shortcut. It requires an
internet connection and does not read data from phone sensors.
