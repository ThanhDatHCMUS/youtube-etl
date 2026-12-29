with T as
(
    select video_id, title, channel_title, category_id, cast(publish_time as timestamp) as publish_time,
           row_number() over(partition by video_id order by trending_date desc) as rank
    from videos
)

select video_id, title, channel_title, category_id, publish_time from T where rank = 1