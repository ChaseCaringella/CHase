create table if not exists public.weekly_workout_schedule (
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
    (6, 'Rest')
on conflict (day_of_week) do nothing;
