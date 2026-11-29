"""Shared headline relevance policy for ingestion and bound SQL reads."""
import json
import re
from pathlib import Path


def policy_parameters():
    policy = json.loads((Path(__file__).resolve().parents[3] / 'config/news_relevance.json').read_text(encoding='utf-8'))
    def pattern(key):
        terms = policy[key]
        if not terms or any(not isinstance(term, str) or not term.strip() for term in terms):
            raise ValueError('Kebijakan relevansi berita tidak valid')
        return r'(^|[^a-z0-9_])(' + '|'.join(re.escape(term.casefold()) for term in terms) + r')($|[^a-z0-9_])'
    return {key + '_pattern': pattern(key) for key in ('include','promotion','retail')}


def relevant_title(title, parameters=None):
    params = parameters or policy_parameters()
    match = lambda key: re.search(params[key + '_pattern'], title or '', re.IGNORECASE) is not None
    return match('include') and not (match('promotion') and match('retail'))


def relevant_articles(articles):
    parameters = policy_parameters()
    return [item for item in articles if relevant_title(item.get('title'), parameters)]
