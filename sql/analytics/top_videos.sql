-- ĐỀ BÀI: 3 video nhiều view nhất ở mỗi nước
-- Kết quả: region, rank, title, channel_title, views (9 dòng)
-- Mỗi video chỉ xuất hiện một lần trong một nước.
--
-- Bảng: videos
-- Một dòng = một video, trong một ngày trending, ở một nước
-- Cột cần dùng: region, video_id, trending_date, title, channel_title, views
--
-- Viết câu SQL của bạn bên dưới, thay cho câu SELECT mẫu.



with T as
(
    select region, video_id, title, channel_title, views,
           row_number() over(partition by region, video_id order by views desc) as rankbydate
    from videos
), T1 
as
(
    select region, video_id, title, channel_title, views,
           row_number() over(partition by region order by views desc) as rankbyregion
    from T
    where rankbydate = 1
)
select region, rankbyregion as rank, title, channel_title, views
from T1
where rankbyregion <= 3