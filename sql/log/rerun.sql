
with T as (
    select *,
           row_number() over (partition by region, trending_date order by started_at desc) as rn
    from logs
)
select *
from T left join dead_etl on T.log_id = dead_etl.log_id
WHERE rn = 1
  AND (status = 'FAILED'
       OR (status = 'RUNNING' AND started_at < now() - INTERVAL 10 MINUTE))
    and (dead_etl.addressed is null or dead_etl.addressed = false)