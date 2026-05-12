"""
Cortex AI Self-Service Analytics — Streamlit App
Runs in two modes:
  LOCAL MODE:  uses pandas + local CSV (no Snowflake needed)
  SNOWFLAKE MODE: uses Snowflake Cortex AI COMPLETE function
Set SNOWFLAKE_MODE=true in environment to enable Snowflake mode.
"""
import streamlit as st
import pandas as pd
import os
from pathlib import Path

DATA_PATH = Path(__file__).parent.parent / 'data' / 'freight.csv'
SNOWFLAKE_MODE = os.environ.get('SNOWFLAKE_MODE', 'false').lower() == 'true'

st.set_page_config(page_title='Freight Analytics AI', page_icon='🚚', layout='wide')

# ── Data loading ──────────────────────────────────────────────
@st.cache_data
def load_data():
    return pd.read_csv(DATA_PATH, parse_dates=['date'])

# ── Local query engine (pandas-based NL→SQL approximation) ───
QUERY_MAP = {
    'delay':      lambda df: df[df['status'] == 'Delayed'].groupby('carrier').agg(delays=('shipment_id','count'), avg_delay_days=('delay_days','mean')).round(1).reset_index().sort_values('delays', ascending=False),
    'carrier':    lambda df: df.groupby('carrier').agg(shipments=('shipment_id','count'), on_time_rate=('on_time','mean'), avg_cost=('cost_usd','mean')).round(2).reset_index().sort_values('shipments', ascending=False),
    'cost':       lambda df: df.groupby('carrier').agg(total_cost=('cost_usd','sum'), avg_cost=('cost_usd','mean')).round(2).reset_index().sort_values('total_cost', ascending=False),
    'route':      lambda df: df.groupby(['origin','destination']).agg(shipments=('shipment_id','count'), avg_cost=('cost_usd','mean'), on_time_rate=('on_time','mean')).round(2).reset_index().sort_values('shipments', ascending=False).head(10),
    'status':     lambda df: df['status'].value_counts().reset_index().rename(columns={'index':'status','status':'count'}),
    'monthly':    lambda df: df.assign(month=df['date'].dt.to_period('M').astype(str)).groupby('month').agg(shipments=('shipment_id','count'), avg_cost=('cost_usd','mean')).reset_index(),
}

QUERY_KEYWORDS = {
    'delay': ['delay', 'late', 'delayed', 'on-time', 'on time'],
    'carrier': ['carrier', 'fedex', 'ups', 'dhl', 'xpo', 'performance'],
    'cost': ['cost', 'expensive', 'cheap', 'spend', 'spending', 'price'],
    'route': ['route', 'origin', 'destination', 'from', 'to'],
    'status': ['status', 'delivered', 'pending', 'cancelled', 'transit'],
    'monthly': ['month', 'monthly', 'trend', 'time', 'quarter'],
}

def classify_query(question: str) -> str:
    q = question.lower()
    for query_type, keywords in QUERY_KEYWORDS.items():
        if any(k in q for k in keywords):
            return query_type
    return 'carrier'

def local_answer(question: str, df: pd.DataFrame):
    query_type = classify_query(question)
    result = QUERY_MAP[query_type](df)
    summaries = {
        'delay':   f"Found **{result['delays'].sum():,}** total delayed shipments. **{result.iloc[0]['carrier']}** has the most delays ({result.iloc[0]['delays']}).",
        'carrier': f"**{result.iloc[0]['carrier']}** handles the most shipments ({result.iloc[0]['shipments']:,}) with an on-time rate of {result.iloc[0]['on_time_rate']:.0%}.",
        'cost':    f"Total freight spend: **${result['total_cost'].sum():,.0f}**. Most expensive carrier: **{result.iloc[0]['carrier']}** (avg ${result.iloc[0]['avg_cost']:,.0f}/shipment).",
        'route':   f"Top route: **{result.iloc[0]['origin']} → {result.iloc[0]['destination']}** with {result.iloc[0]['shipments']} shipments.",
        'status':  f"Most shipments are **{result.iloc[0]['status']}** ({result.iloc[0]['count']:,} shipments).",
        'monthly': f"Showing monthly shipment trend across **{len(result)}** months.",
    }
    return summaries[query_type], result

# ── Snowflake mode ────────────────────────────────────────────
def snowflake_answer(question: str):
    import snowflake.connector
    conn = snowflake.connector.connect(
        user=os.environ['SNOWFLAKE_USER'],
        password=os.environ['SNOWFLAKE_PASSWORD'],
        account=os.environ['SNOWFLAKE_ACCOUNT'],
    )
    prompt = f"""You are a freight analytics assistant. Answer this question using SQL on a FREIGHT table
with columns: shipment_id, date, carrier, origin, destination, status, delay_days, cost_usd, weight_kg, on_time.
Question: {question}
Return only the SQL query, no explanation."""

    cursor = conn.cursor()
    cursor.execute(f"SELECT SNOWFLAKE.CORTEX.COMPLETE('mistral-large', '{prompt}')")
    sql = cursor.fetchone()[0].strip()
    cursor.execute(sql)
    result = pd.DataFrame(cursor.fetchall(), columns=[d[0] for d in cursor.description])
    cursor.close()
    conn.close()
    return sql, result

# ── UI ────────────────────────────────────────────────────────
st.title('🚚 Freight Analytics — AI Assistant')
st.caption('Ask questions about your freight data in plain English')

if not SNOWFLAKE_MODE:
    st.info('Running in **Local Demo Mode** — using pandas. Set `SNOWFLAKE_MODE=true` to connect to Snowflake Cortex AI.', icon='ℹ️')

df = load_data()

with st.sidebar:
    st.header('📊 Dataset Overview')
    st.metric('Total Shipments', f'{len(df):,}')
    st.metric('Date Range', f"{df['date'].min().strftime('%b %Y')} – {df['date'].max().strftime('%b %Y')}")
    st.metric('Total Carriers', df['carrier'].nunique())
    st.metric('On-Time Rate', f"{df['on_time'].mean():.1%}")
    st.divider()
    st.markdown('**Sample Questions:**')
    sample_qs = [
        'Which carrier has the most delays?',
        'What is the total cost by carrier?',
        'Show me the top routes by shipment volume',
        'What is the monthly shipment trend?',
        'Show carrier performance comparison',
    ]
    for q in sample_qs:
        if st.button(q, use_container_width=True):
            st.session_state['question'] = q

question = st.text_input('Ask a question:', value=st.session_state.get('question', ''), placeholder='e.g. Which carrier has the most delays?')

if question:
    with st.spinner('Analyzing...'):
        if SNOWFLAKE_MODE:
            sql, result = snowflake_answer(question)
            st.code(sql, language='sql')
            st.dataframe(result, use_container_width=True)
        else:
            summary, result = local_answer(question, df)
            st.success(summary)
            st.dataframe(result, use_container_width=True)
            if 'monthly' in classify_query(question):
                st.line_chart(result.set_index('month')['shipments'])
            elif len(result) <= 10 and result.select_dtypes('number').shape[1] > 0:
                num_col = result.select_dtypes('number').columns[0]
                cat_col = result.columns[0]
                st.bar_chart(result.set_index(cat_col)[num_col])
