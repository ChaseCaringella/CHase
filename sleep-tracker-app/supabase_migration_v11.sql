create table if not exists public.personal_goals (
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

create index if not exists personal_goals_created_at_idx
    on public.personal_goals (created_at desc);
