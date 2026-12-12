create table public.sleep_logs (
    id bigint generated always as identity primary key,
    log_date date not null,
    bedtime text not null,
    wake_time text not null,
    latency_mins integer not null,
    night_awakenings integer not null,
    wake_after_sleep_mins integer not null,
    sleep_quality integer not null,
    caffeine_consumed boolean not null default false,
    caffeine_cutoff text,
    screen_time_mins integer not null,
    stress integer not null,
    morning_mood integer not null,
    sleep_score integer not null,
    score_version smallint not null default 2,
    created_at timestamptz not null default now()
);

alter table public.sleep_logs enable row level security;

grant select, insert, update, delete on public.sleep_logs to service_role;

create table public.energy_checkins (
    id bigint generated always as identity primary key,
    recorded_at timestamptz not null default now(),
    energy_level smallint not null
        check (energy_level between 1 and 100)
);

alter table public.energy_checkins enable row level security;

grant select, insert on public.energy_checkins to service_role;
grant usage, select on sequence public.energy_checkins_id_seq to service_role;

create table public.gym_logs (
    id bigint generated always as identity primary key,
    workout_date date not null,
    day_type text not null,
    exercise text not null,
    set_number integer not null check (set_number > 0),
    weight numeric(8, 2) not null check (weight > 0),
    weight_unit text not null check (weight_unit in ('lb', 'kg')),
    reps integer not null check (reps > 0),
    rpe numeric(3, 1) not null check (rpe between 1 and 10),
    volume numeric(10, 2) not null check (volume > 0),
    est_1rm numeric(10, 2) not null check (est_1rm > 0),
    created_at timestamptz not null default now()
);

alter table public.gym_logs enable row level security;

grant select, insert, update, delete on public.gym_logs to service_role;
grant usage, select on sequence public.gym_logs_id_seq to service_role;

create table public.oral_health_logs (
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

create index oral_health_logs_date_idx
    on public.oral_health_logs (routine_date desc);

create table public.oral_health_preferences (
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

create table public.skincare_products (
    id bigint generated always as identity primary key,
    routine_period text not null check (routine_period in ('Morning', 'Evening')),
    product_name text not null check (length(btrim(product_name)) > 0),
    product_type text not null default 'Other',
    display_order integer not null default 0 check (display_order >= 0),
    active boolean not null default true,
    created_at timestamptz not null default now()
);

alter table public.skincare_products enable row level security;

grant select, insert, update on public.skincare_products to service_role;
grant usage, select on sequence public.skincare_products_id_seq to service_role;

create index skincare_products_routine_idx
    on public.skincare_products (active, routine_period, display_order, id);

create table public.skincare_logs (
    id bigint generated always as identity primary key,
    routine_date date not null,
    routine_period text not null check (routine_period in ('Morning', 'Evening')),
    product_id bigint references public.skincare_products(id) on delete set null,
    product_name text not null,
    completed boolean not null default false,
    logged_at timestamptz not null default now(),
    unique (routine_date, product_id)
);

alter table public.skincare_logs enable row level security;

grant select, insert, update on public.skincare_logs to service_role;
grant usage, select on sequence public.skincare_logs_id_seq to service_role;

create index skincare_logs_date_idx
    on public.skincare_logs (routine_date desc);

create table public.app_goals (
    goal_key text primary key,
    goal_value numeric(10, 2) not null,
    updated_at timestamptz not null default now()
);

alter table public.app_goals enable row level security;

grant select, insert, update on public.app_goals to service_role;

create table public.step_logs (
    log_date date primary key,
    step_count integer not null check (step_count >= 0),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

alter table public.step_logs enable row level security;

grant select, insert, update, delete on public.step_logs to service_role;

create table public.supplements (
    id bigint generated always as identity primary key,
    supplement_name text not null check (length(btrim(supplement_name)) > 0),
    default_dose text not null default '',
    active boolean not null default true,
    created_at timestamptz not null default now()
);

alter table public.supplements enable row level security;

grant select, insert, update on public.supplements to service_role;
grant usage, select on sequence public.supplements_id_seq to service_role;

create table public.supplement_logs (
    id bigint generated always as identity primary key,
    log_date date not null,
    supplement_id bigint not null
        references public.supplements(id) on delete restrict,
    supplement_name text not null,
    taken boolean not null default false,
    dose text not null default '',
    created_at timestamptz not null default now(),
    unique (log_date, supplement_id)
);

alter table public.supplement_logs enable row level security;

grant select, insert, update, delete on public.supplement_logs to service_role;
grant usage, select on sequence public.supplement_logs_id_seq to service_role;

create index supplement_logs_date_idx
    on public.supplement_logs (log_date desc);

create table public.nutrition_logs (
    log_date date primary key,
    calories numeric(8, 1) not null check (calories >= 0),
    protein_g numeric(8, 2) not null check (protein_g >= 0),
    carbs_g numeric(8, 2) not null check (carbs_g >= 0),
    fat_g numeric(8, 2) not null check (fat_g >= 0),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

alter table public.nutrition_logs enable row level security;

grant select, insert, update, delete on public.nutrition_logs to service_role;

create table public.personal_goals (
    id bigint generated always as identity primary key,
    title text not null check (length(btrim(title)) > 0),
    notes text not null default '',
    target_date date,
    completed_at timestamptz,
    created_at timestamptz not null default now()
);

alter table public.personal_goals enable row level security;

grant select, insert, update, delete on public.personal_goals to service_role;
grant usage, select on sequence public.personal_goals_id_seq to service_role;

create index personal_goals_created_at_idx
    on public.personal_goals (created_at desc);

create table public.weekly_workout_schedule (
    day_of_week smallint primary key check (day_of_week between 0 and 6),
    workout_day text not null check (
        workout_day in (
            'Rest',
            'Push A',
            'Pull A',
            'Leg A',
            'Push B',
            'Pull B',
            'Leg B'
        )
    ),
    updated_at timestamptz not null default now()
);

alter table public.weekly_workout_schedule enable row level security;

grant select, insert, update, delete
    on public.weekly_workout_schedule to service_role;

insert into public.weekly_workout_schedule (day_of_week, workout_day)
values
    (0, 'Push A'),
    (1, 'Pull A'),
    (2, 'Leg A'),
    (3, 'Push B'),
    (4, 'Pull B'),
    (5, 'Leg B'),
    (6, 'Rest');

create table public.streak_achievements (
    achievement_key text primary key,
    source_tracker text not null,
    streak_days integer not null check (streak_days >= 7),
    unlocked_at timestamptz not null default now()
);

alter table public.streak_achievements enable row level security;

grant select, insert, update on public.streak_achievements to service_role;
