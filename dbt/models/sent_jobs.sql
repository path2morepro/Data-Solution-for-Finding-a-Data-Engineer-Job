-- Every job I was sent: one row per job, one file per email
-- Written by scripts/tracking.py after the email is sent

select *
from read_json(
    '{{ raw_path("tracking/sent/*.json") }}',
    columns = {
        user_id: 'text', ad_id: 'text', sent_at: 'timestamp', place: 'int', source: 'text', area: 'text',
        title: 'text', company: 'text', city: 'text', level: 'text', published_at: 'timestamp',
        first_seen: 'date', deadline: 'timestamp', link: 'text', ad_text: 'text'
    }
)
