create table if not exists public.app_goals (
    goal_key text primary key,
    goal_value numeric(10, 2) not null,
    updated_at timestamptz not null default now()
);

alter table public.app_goals enable row level security;

grant select, insert, update on public.app_goals to service_role;

grant select, insert, update, delete on public.sleep_logs to service_role;
grant select, insert, update, delete on public.gym_logs to service_role;
