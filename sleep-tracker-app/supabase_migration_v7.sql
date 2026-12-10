create table if not exists public.oral_health_logs (
    id bigint generated always as identity primary key,
    routine_date date not null,
    action text not null check (
        action in ('morning_brush', 'evening_brush', 'interdental_cleaning')
    ),
    completed_at timestamptz not null default now(),
    interdental_method text check (
        interdental_method is null or interdental_method in (
            'Floss',
            'Floss picks',
            'Interdental brush',
            'Water flosser',
            'Other'
        )
    ),
    check (
        action = 'interdental_cleaning' or interdental_method is null
    ),
    unique (routine_date, action)
);

alter table public.oral_health_logs enable row level security;

grant select, insert, update, delete on public.oral_health_logs to service_role;
grant usage, select on sequence public.oral_health_logs_id_seq to service_role;

create index if not exists oral_health_logs_date_idx
    on public.oral_health_logs (routine_date desc);

create table if not exists public.oral_health_preferences (
    id smallint primary key default 1 check (id = 1),
    morning_brush_reminder_enabled boolean not null default true,
    evening_brush_reminder_enabled boolean not null default true,
    interdental_cleaning_reminder_enabled boolean not null default true,
    morning_reminder_time time not null default '08:00',
    evening_reminder_time time not null default '21:00',
    interdental_reminder_time time not null default '20:30',
    interdental_method text not null default 'Floss' check (
        interdental_method in (
            'Floss',
            'Floss picks',
            'Interdental brush',
            'Water flosser',
            'Other'
        )
    ),
    morning_cue text not null default 'After getting ready'
        check (length(morning_cue) <= 120),
    evening_cue text not null default 'Before getting into bed'
        check (length(evening_cue) <= 120),
    interdental_cue text not null default 'Keep supplies by your toothbrush'
        check (length(interdental_cue) <= 120),
    updated_at timestamptz not null default now()
);

alter table public.oral_health_preferences enable row level security;

grant select, insert, update on public.oral_health_preferences to service_role;
