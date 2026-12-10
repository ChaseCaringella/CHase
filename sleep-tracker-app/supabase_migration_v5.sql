create table if not exists public.skincare_products (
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

create index if not exists skincare_products_routine_idx
    on public.skincare_products (active, routine_period, display_order, id);

create table if not exists public.skincare_logs (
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

create index if not exists skincare_logs_date_idx
    on public.skincare_logs (routine_date desc);
