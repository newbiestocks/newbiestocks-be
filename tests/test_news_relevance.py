import importlib
import pytest
from app.db.formula import validate_sql
from app.modules.news.relevance import relevant_title, relevant_articles, policy_parameters


@pytest.mark.parametrize('title,expected', [
    ('Diskon TV dan kulkas di Transmart hingga 50 persen',False),
    ('Investor bisa belanja promo TV di Transmart',False),
    ('Saham ritel naik saat Transmart promo diskon kulkas',False),
    ('Liburan murah dan tiket hotel promo',False),
    ('IHSG menguat, saham BBCA diborong investor asing',True),
    ('Emiten ritel laporkan laba bersih naik',True),
    ('Transmart ekspansi lewat akuisisi perusahaan ritel',True),
    ('Inflasi turun, Bank Indonesia tahan suku bunga',True),
    ('Rupiah melemah terhadap dolar AS',True),
    ('Harga minyak dan harga emas melonjak',True),
    ('Indonesia stocks rally after central bank interest rate cut',True),
    ('Diskon saham membuat valuasi emiten menarik',True),
    ('Aktivitas warga di sekitar rumah sakit',False),
    ('Sahamnya menjadi bahan pembicaraan',False),
    ('',False),
])
def test_headline_relevance_and_promo_exclusions(title,expected):
    assert relevant_title(title) is expected


def test_filter_preserves_only_relevant_original_rows():
    good={'title':'IHSG menguat','url':'https://example.invalid/good'}
    assert relevant_articles([{'title':'Promo kulkas Transmart'},good]) == [good]


@pytest.mark.parametrize('name', ['news.articles','news.market-context'])
def test_news_formula_contract_filter_and_ordering(name):
    sql=importlib.import_module('migrations.versions.042_news_relevance').FORMULAS[name]
    validate_sql(sql,name)
    assert 'title ~* :include_pattern' in sql
    assert 'NOT (title ~* :promotion_pattern AND title ~* :retail_pattern)' in sql
    assert sql.index('WHERE') < sql.index('ORDER BY')
    assert 'LIMIT' not in sql  # Executor adds bound pagination after relevance.


@pytest.mark.parametrize('module_name', ['rss','repository'])
def test_storage_rejects_promotions_before_insert(monkeypatch,module_name):
    module=importlib.import_module('app.modules.news.'+module_name)
    inserted=[]
    class Connection:
        rowcount=1
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def execute(self,sql,params=None):
            if 'INSERT INTO news_article' in str(sql):inserted.append(params['title'])
            return self
    class Engine:
        def begin(self):return Connection()
    monkeypatch.setattr(module,'get_engine',lambda:Engine())
    articles=[{'title':'Investor belanja promo TV di Transmart'}, {'title':'IHSG menguat'}]
    result=module.store('rss.test',articles,True) if module_name=='rss' else module.store_articles(articles)
    assert result==1
    assert inserted==['IHSG menguat']
