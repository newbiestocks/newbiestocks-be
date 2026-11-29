"""Ringkasan status data yang sudah tersimpan, tanpa menghubungi provider."""
from datetime import timezone

from sqlalchemy import text
from app.db.connection import get_engine


def data_status():
    with get_engine().connect() as connection:
        # One statement gives operational inventory and provider metadata in one snapshot.
        row = connection.execute(text("""
            WITH maintenance AS (
                SELECT 'bei' AS domain,max(fetched_at) AS last_import_at,
                    max(market_date) AS latest_date,count(*) > 0 AS has_data
                FROM bei_eod_summary WHERE source='bei.public.eod'
                UNION ALL
                SELECT 'ihsg',max(fetched_at),max(market_date),count(*) > 0
                FROM market_close WHERE source='yahoo.finance' AND symbol='^JKSE'
                UNION ALL
                SELECT 'news',max(fetched_at),
                    max((source_seen_at AT TIME ZONE 'Asia/Jakarta')::date),count(*) > 0
                FROM news_article
                UNION ALL
                SELECT 'calendar',max(fetched_at),
                    max(COALESCE(scheduled_date,(scheduled_at AT TIME ZONE 'Asia/Jakarta')::date)),count(*) > 0
                FROM calendar_event
                UNION ALL
                SELECT 'intelligence',max(created_at),max(signal_date),count(*) > 0
                FROM market_signal WHERE is_current AND source='bei.public.eod'
                UNION ALL
                SELECT 'fundamental',max(fetched_at),max(fiscal_period),count(*) > 0
                FROM stock_fundamental
            )
            SELECT CURRENT_TIMESTAMP AS checked_at,
                (SELECT jsonb_object_agg(domain,jsonb_build_object(
                    'last_import_at',last_import_at,'latest_date',latest_date,'has_data',has_data
                )) FROM maintenance) AS maintenance,
                (SELECT COALESCE(jsonb_agg(p ORDER BY p.provider),'[]'::jsonb)
                    FROM (SELECT provider,status,last_attempt,last_success FROM provider_sync) p
                ) AS providers
        """)).mappings().one()
    maintenance = row['maintenance']
    providers = row['providers']
    latest = {name: maintenance[domain]['last_import_at'] for name, domain in (
        ('market', 'bei'), ('fundamental', 'fundamental'), ('calendar', 'calendar'),
        ('news', 'news'), ('ihsg', 'ihsg'),
    )}
    gdelt = next((item for item in providers if item['provider'] == 'gdelt'), None)
    return {
        'latest_import': latest, 'gdelt': gdelt, 'providers': providers,
        'checked_at': row['checked_at'].astimezone(timezone.utc).isoformat(),
        'maintenance': maintenance,
    }
