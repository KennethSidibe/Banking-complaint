# 1

select * from complaint where status = "OPEN";

# 2

select * from complaint where priority  = 'high' and status != 'CLOSED';

# 3

select status, count(*) as complaint_count
from complaint
group by status
order by complaint_count DESC;

# 4

select category, count(*) as number_of_categories
from complaint
group by category
order by number_of_categories DESC;

# 5

select * from complaint where customer_id = 'CUS001';

# 6

select * from complaint
where status = 'OPEN'
and received_at between '2025-01-01 00:00:00' and '2025-01-23 00:00:00';

# 7

SELECT c.complaint_id, c.status
FROM complaint c
LEFT JOIN complaint_status_history h
       ON h.complaint_id = c.complaint_id
      AND h.new_status = 'CLOSED'
WHERE c.status = 'CLOSED'
  AND h.history_id IS NULL;

# 8

# Show the ten most recently opened complaints

select * from complaint
where status = 'OPEN'
order by complaint.received_at DESC
limit 10;
