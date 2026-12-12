create table if not exists public.supplements (
    id bigint generated always as identity primary key,
    supplement_name text not null check (length(btrim(supplement_name)) > 0),
    default_dose text not null default '',
    active boolean not null default true,
    created_at timestamptz not null default now()
);

alter table public.supplements enable row level security;

grant select, insert, update on public.supplements to service_role;
grant usage, select on sequence public.supplements_id_seq to service_role;

create table if not exists public.supplement_logs (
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

create index if not exists supplement_logs_date_idx
    on public.supplement_logs (log_date desc);

create table if not exists public.nutrition_logs (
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
