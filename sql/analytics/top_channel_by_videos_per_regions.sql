

with T as
(
    select region, channel_title, count(distinct f.video_id) as total_videos
    from fact_trending f join dim_video d on f.video_id = d.video_id
    group by region, channel_title
),
T1 as
(
    select region, channel_title, total_videos,
        row_number() over(partition by region order by total_videos desc) as rankbychannel
    from T
)

select region, channel_title, total_videos, rankbychannel
from T1
where rankbychannel <= 5