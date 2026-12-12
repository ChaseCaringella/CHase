create table if not exists public.step_logs (
    log_date date primary key,
    step_count integer not null check (step_count >= 0),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

alter table public.step_logs enable row level security;

grant select, insert, update, delete on public.step_logs to service_role;
