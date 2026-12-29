SELECT category_id,
       MAX(category_name) AS category_name
FROM videos
GROUP BY category_id