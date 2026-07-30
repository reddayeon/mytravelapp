import streamlit as st
import pandas as pd
import requests
import plotly.express as px

# -----------------------------------------------------------------------------
# 1. 스트림릿 페이지 기본 설정
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="전국 시군구 인구 및 고령화 지도",
    page_icon="🗺️",
    layout="wide"
)

# -----------------------------------------------------------------------------
# 2. 데이터 불러오기 및 전처리 (캐싱을 적용하여 속도 최적화)
# -----------------------------------------------------------------------------
@st.cache_data
def load_boundary_data():
    """GeoJSON 시군구 경계 데이터를 불러오는 함수"""
    geojson_url = "https://raw.githubusercontent.com/greatsong/modudata/main/data/boundaries/sigungu_kr.geojson"
    response = requests.get(geojson_url)
    return response.json()

@st.cache_data
def load_population_data():
    """인구 CSV.GZ 데이터를 불러오고 최신 연도 기준으로 시군구별 인구를 집계하는 함수"""
    csv_url = "https://raw.githubusercontent.com/greatsong/modudata/main/data/population_yearly.csv.gz"
    
    # '코드' 열은 반드시 문자열(str)로 지정하여 읽어옵니다. (앞자리 '0' 손실 방지 및 코드 매칭용)
    df = pd.read_csv(csv_url, compression='gzip', dtype={'코드': str})
    
    # 1. 가장 최신 연도 데이터만 필터링
    latest_year = df['연도'].max()
    df_latest = df[df['연도'] == latest_year].copy()
    
    # 2. '코드' 10자리 중 앞 5자리를 잘라 시군구 코드로 생성
    df_latest['시군구코드'] = df_latest['코드'].str[:5]
    
    # 3. 나이별 열 분류하기
    # '계_X세' 형태의 열만 추출
    total_pop_cols = [c for c in df_latest.columns if c.startswith('계_')]
    
    # 65세 이상 열 정의 ('계_65세' ~ '계_99세', '계_100세 이상')
    elderly_cols = []
    for c in total_pop_cols:
        age_str = c.replace('계_', '').replace('세 이상', '').replace('세', '')
        if age_str.isdigit():
            if int(age_str) >= 65:
                elderly_cols.append(c)
        elif c == '계_100세 이상':
            elderly_cols.append(c)
            
    # 중학생(13~15세), 고등학생(16~18세) 열 정의
    middle_cols = [f'계_{age}세' for age in range(13, 16) if f'계_{age}세' in df_latest.columns]
    high_cols = [f'계_{age}세' for age in range(16, 19) if f'계_{age}세' in df_latest.columns]
    
    # 4. 시군구 단위로 인구 합산 (그룹화)
    # 시도, 시군구 명칭도 함께 가져오기 위해 첫 번째 값(first) 사용
    agg_dict = {col: 'sum' for col in total_pop_cols}
    agg_dict['시도'] = 'first'
    agg_dict['시군구'] = 'first'
    
    df_sigungu = df_latest.groupby('시군구코드', as_index=False).agg(agg_dict)
    
    # 5. 주요 인구 수 및 비율 계산
    df_sigungu['총인구'] = df_sigungu[total_pop_cols].sum(axis=1)
    df_sigungu['65세이상인구'] = df_sigungu[elderly_cols].sum(axis=1)
    df_sigungu['고령화율'] = (df_sigungu['65세이상인구'] / df_sigungu['총인구']) * 100
    
    df_sigungu['중고등인구'] = df_sigungu[middle_cols + high_cols].sum(axis=1)
    df_sigungu['중고등비율'] = (df_sigungu['중고등인구'] / df_sigungu['총인구']) * 100
    
    # 6. 고령화율 5단계 구간 나누기 (범주화)
    # 지정된 경계값: 19%, 23%, 28%, 38%
    bins = [-1, 19, 23, 28, 38, 100]
    labels = ['19% 미만', '19% 이상 ~ 23% 미만', '23% 이상 ~ 28% 미만', '28% 이상 ~ 38% 미만', '38% 이상']
    
    df_sigungu['고령화율구간'] = pd.cut(
        df_sigungu['고령화율'], 
        bins=bins, 
        labels=labels, 
        right=False
    )
    
    return df_sigungu, latest_year

# 데이터 로딩 진행
geojson_data = load_boundary_data()
df_sigungu, latest_year = load_population_data()

# -----------------------------------------------------------------------------
# 3. 화면 대시보드 헤더
# -----------------------------------------------------------------------------
st.title("🗺️ 대한민국 시군구별 고령화율 단계구분도")
st.markdown(f"**기준 연도:** {latest_year}년 | **데이터 출처:** 행정안전부 읍·면·동 주민등록 인구 통계")
st.divider()

# -----------------------------------------------------------------------------
# 4. Plotly를 활용한 시군구 단계구분도 (Choropleth Map) 생성
# -----------------------------------------------------------------------------
# 구간별 색상 팔레트 (옅은 파란색 -> 진한 빨간색/자주색 5단계)
color_map = {
    '19% 미만': '#edf8fb',
    '19% 이상 ~ 23% 미만': '#b2e2e2',
    '23% 이상 ~ 28% 미만': '#66c2a4',
    '28% 이상 ~ 38% 미만': '#2ca25f',
    '38% 이상': '#006d2c'
}

# 지도 그래프 생성
fig = px.choropleth_mapbox(
    df_sigungu,
    geojson=geojson_data,
    locations='시군구코드',             # 데이터의 매칭 키
    featureidkey='properties.코드',      # GeoJSON의 매칭 키 (5자리 코드)
    color='고령화율구간',                # 색상 기준 열 (5단계 범주)
    color_discrete_map=color_map,      # 단계별 지정 색상
    category_orders={'고령화율구간': ['19% 미만', '19% 이상 ~ 23% 미만', '23% 이상 ~ 28% 미만', '28% 이상 ~ 38% 미만', '38% 이상']},
    center={"lat": 35.8, "lon": 127.8}, # 대한민국 중심 좌표
    zoom=6.2,                           # 초기 확대 배율
    mapbox_style="white-bg",            # 배경 지도 타일 없이 경계선만 표시
    hover_name='시군구',                 # 마우스 오버 시 굵게 표시할 이름
    hover_data={
        '시군구코드': False,              # 코드 숨김
        '시도': True,                   # 시도 표시
        '고령화율': ':.1f',              # 소수점 첫째 자리까지 표시
        '고령화율구간': False            # 구간 텍스트 숨김
    },
    labels={
        '시도': '시도',
        '고령화율': '65세 이상 비율(%)',
        '고령화율구간': '고령화율 구간'
    }
)

# 지도 레이아웃 세부 조정 (배경선 및 여백 제거)
fig.update_layout(
    margin={"r": 0, "t": 10, "l": 0, "b": 10},
    legend_title_text='<b>고령화율 구간</b>',
    legend=dict(
        yanchor="top",
        y=0.98,
        xanchor="left",
        x=0.01,
        bgcolor="rgba(255, 255, 255, 0.8)"
    )
)

# 지도 위에 경계선 스타일링 (얇은 회색선)
fig.update_traces(
    marker_line_width=0.5,
    marker_line_color="#888888"
)

# 스트림릿 화면에 지도 출력
st.plotly_chart(fig, use_container_width=True)

st.divider()

# -----------------------------------------------------------------------------
# 5. 중·고등학생 비율 상위 10개 및 하위 10개 지역 표 나란히 배치
# -----------------------------------------------------------------------------
st.subheader("🏫 중·고등학생 인구 비율 상위 / 하위 10개 시군구")
st.caption("전체 인구 대비 중학생 및 고등학생(13세~18세) 인구 비율 기준입니다.")

# 데이터 정렬
df_sorted = df_sigungu.sort_values(by='중고등비율', ascending=False)

# 상위 10개 지역
top_10 = df_sorted.head(10)[['시도', '시군구', '총인구', '중고등인구', '중고등비율']].copy()
top_10.reset_index(drop=True, inplace=True)
top_10.index = top_10.index + 1  # 순위를 1부터 시작
top_10.columns = ['시도', '시군구', '총인구(명)', '중·고등 인구(명)', '중·고등 비율(%)']

# 하위 10개 지역 (비율 낮은 순)
bottom_10 = df_sorted.tail(10).iloc[::-1][['시도', '시군구', '총인구', '중고등인구', '중고등비율']].copy()
bottom_10.reset_index(drop=True, inplace=True)
bottom_10.index = bottom_10.index + 1  # 순위를 1부터 시작
bottom_10.columns = ['시도', '시군구', '총인구(명)', '중·고등 인구(명)', '중·고등 비율(%)']

# 2개 칼럼 레이아웃으로 표 나란히 표시
col1, col2 = st.columns(2)

with col1:
    st.markdown("### 🔝 중·고등학생 비율 **높은** 지역 TOP 10")
    st.dataframe(
        top_10.style.format({
            '총인구(명)': '{:,}',
            '중·고등 인구(명)': '{:,}',
            '중·고등 비율(%)': '{:.2f}%'
        }),
        use_container_width=True
    )

with col2:
    st.markdown("### 🔻 중·고등학생 비율 **낮은** 지역 TOP 10")
    st.dataframe(
        bottom_10.style.format({
            '총인구(명)': '{:,}',
            '중·고등 인구(명)': '{:,}',
            '중·고등 비율(%)': '{:.2f}%'
        }),
        use_container_width=True
    )
