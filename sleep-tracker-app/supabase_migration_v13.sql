create table if not exists public.streak_achievements (
    achievement_key text primary key,
    source_tracker text not null,
    streak_days integer not null check (streak_days >= 7),
    unlocked_at timestamptz not null default now()
);

alter table public.streak_achievements enable row level security;

grant select, insert, update on public.streak_achievements to service_role;
