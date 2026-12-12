create table if not exists public.gym_workout_drafts (
    id smallint primary key check (id = 1),
    draft_data jsonb not null,
    updated_at timestamptz not null default now()
);

alter table public.gym_workout_drafts enable row level security;

grant select, insert, update, delete on public.gym_workout_drafts to service_role;
