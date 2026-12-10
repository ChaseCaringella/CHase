create table if not exists public.personal_care_logs (
    id bigint generated always as identity primary key,
    routine_date date not null,
    routine_type text not null check (routine_type in ('AM', 'PM')),
    skin_steps text[] not null default '{}',
    hair_steps text[] not null default '{}',
    hygiene_steps text[] not null default '{}',
    skin_products text not null default '',
    hair_products text not null default '',
    skin_rating smallint not null check (skin_rating between 1 and 5),
    hair_rating smallint not null check (hair_rating between 1 and 5),
    skin_notes text not null default '',
    hair_notes text not null default '',
    created_at timestamptz not null default now()
);

alter table public.personal_care_logs enable row level security;

grant select, insert on public.personal_care_logs to service_role;
grant usage, select on sequence public.personal_care_logs_id_seq to service_role;

create index if not exists personal_care_logs_date_idx
    on public.personal_care_logs (routine_date desc);

create index if not exists personal_care_logs_date_type_idx
    on public.personal_care_logs (routine_date, routine_type);
