import streamlit as st
import pandas as pd
import requests
import plotly.express as px
from datetime import datetime, timedelta

# -----------------------------------------------------------------------------
# 1. 스트림릿 페이지 기본 설정
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="🗺️ 나만의 맞춤 여행 계획 도우미",
    page_icon="📅",
    layout="wide"
)

# 세션 상태(Session State) 초기화 - 작성 중인 일정 보존용
if 'itinerary' not in st.session_state:
    st.session_state.itinerary = []  # 여행 세부 일정 리스트
if 'selected_sigungu' not in st.session_state:
    st.session_state.selected_sigungu = {"코드": "42150", "이름": "강원특별자치도 강릉시"}

# -----------------------------------------------------------------------------
# 2. GeoJSON 시군구 경계 데이터 로딩 (캐싱)
# -----------------------------------------------------------------------------
@st.cache_data
def load_geojson():
    """전국 255개 시군구 경계 GeoJSON 데이터를 불러오는 함수"""
    url = "https://raw.githubusercontent.com/greatsong/modudata/main/data/boundaries/sigungu_kr.geojson"
    response = requests.get(url)
    return response.json()

geojson_data = load_geojson()

# GeoJSON의 모든 시군구 목록을 파이썬 데이터프레임으로 전환
sigungu_list = []
for f in geojson_data['features']:
    props = f['properties']
    sigungu_list.append({
        '코드': props['코드'],
        '시도': props['시도'],
        '시군구': props['시군구'],
        '풀네임': f"{props['시도']} {props['시군구']}"
    })
df_sigungu = pd.DataFrame(sigungu_list)

# -----------------------------------------------------------------------------
# 3. 사이드바 - 여행 기본 정보 및 스타일 세팅
# -----------------------------------------------------------------------------
st.sidebar.title("📝 여행 기본 계획 세우기")

# 여행 제목 입력
trip_title = st.sidebar.text_input("1. 여행 제목", value="신나는 힐링 여행")

# 여행 기간 선택
today = datetime.now().date()
date_range = st.sidebar.date_input(
    "2. 여행 일정 (시작일 ~ 종료일)",
    value=(today, today + timedelta(days=1)),
    min_value=today
)

# 날짜 계산
if isinstance(date_range, tuple) and len(date_range) == 2:
    start_date, end_date = date_range
    total_days = (end_date - start_date).days + 1
else:
    start_date = today
    end_date = today
    total_days = 1

# 기타 동행 및 예산 설정
st.sidebar.markdown("---")
companion = st.sidebar.selectbox("3. 동행자", ["👨‍👩‍👧‍👦 가족", "👩‍❤️‍👨 연인", "🧑‍🤝‍🧑 친구", "👤 나 홀로"])
mbti = st.sidebar.selectbox("4. 나의 MBTI", ["INFP", "INFJ", "INTP", "INTJ", "ISFP", "ISFJ", "ISTP", "ISTJ",
                                            "ENFP", "ENFJ", "ENTP", "ENTJ", "ESFP", "ESFJ", "ESTP", "ESTJ"])
budget = st.sidebar.number_input("5. 목표 총 예산 (원)", min_value=0, value=500000, step=50000)

# -----------------------------------------------------------------------------
# 4. 메인 화면 - 목적지 선택 (지도 인터랙션)
# -----------------------------------------------------------------------------
st.title(f"✈️ {trip_title}")
st.caption(f"🗓️ 일정: {start_date} ~ {end_date} ({total_days}일간) | 👥 동행: {companion} | 🧠 MBTI: {mbti}")

st.subheader("1️⃣ 목적지 지역 선택하기")
st.markdown("지도에서 원하는 **시군구를 클릭**하거나 드롭다운 목록에서 목적지를 선택하세요.")

# 드롭다운으로 목적지 직접 선택도 가능하게 설정
selected_full_name = st.selectbox(
    "목적지 시군구 검색/선택",
    options=df_sigungu['풀네임'].tolist(),
    index=df_sigungu[df_sigungu['코드'] == st.session_state.selected_sigungu['코드']].index[0]
)

# 선택된 시군구 정보 업데이트
matched_row = df_sigungu[df_sigungu['풀네임'] == selected_full_name].iloc[0]
st.session_state.selected_sigungu = {"코드": matched_row['코드'], "이름": matched_row['풀네임']}

# 지도에 선택한 지역 강조 표시
df_sigungu['선택여부'] = '기타 지역'
df_sigungu.loc[df_sigungu['코드'] == st.session_state.selected_sigungu['코드'], '선택여부'] = '📍 선택한 목적지'

# 지도 시각화
color_map = {'📍 선택한 목적지': '#FF3B30', '기타 지역': '#E5E5EA'}

fig = px.choropleth_mapbox(
    df_sigungu,
    geojson=geojson_data,
    locations='코드',
    featureidkey='properties.코드',
    color='선택여부',
    color_discrete_map=color_map,
    center={"lat": 35.8, "lon": 127.8},
    zoom=6.0,
    mapbox_style="white-bg",
    hover_name='시군구',
    hover_data={'시도': True, '코드': False, '선택여부': False}
)

fig.update_layout(
    margin={"r": 0, "t": 0, "l": 0, "b": 0},
    clickmode='event+select',
    legend=dict(yanchor="top", y=0.98, xanchor="left", x=0.01)
)
fig.update_traces(marker_line_width=0.6, marker_line_color="#888888")

# 스트림릿 지도를 출력하고 클릭 이벤트 감지
map_event = st.plotly_chart(fig, use_container_width=True, on_select="rerun")

# 지도를 클릭했을 때 선택된 시군구 자동 업데이트 처리
if map_event and "selection" in map_event and "points" in map_event["selection"]:
    points = map_event["selection"]["points"]
    if len(points) > 0:
        clicked_code = points[0]["location"]
        clicked_row = df_sigungu[df_sigungu['코드'] == clicked_code]
        if not clicked_row.empty:
            st.session_state.selected_sigungu = {
                "코드": clicked_code,
                "이름": clicked_row.iloc[0]['풀네임']
            }

st.success(f"🎯 현재 선택된 여행 목적지: **{st.session_state.selected_sigungu['이름']}**")
st.divider()

# -----------------------------------------------------------------------------
# 5. 세부 세부 일정 플래너 (일자별 세부 동선 작성)
# -----------------------------------------------------------------------------
st.subheader("2️⃣ 일자별 세부 동선 & 일정 작성하기")

# 일정 등록 폼 생성
with st.expander("➕ 새 일정 추가하기", expanded=True):
    col_day, col_time, col_place, col_cost = st.columns([1, 1, 2, 1])
    
    with col_day:
        day_option = st.selectbox("일차", [f"{i+1}일차" for i in range(total_days)])
    with col_time:
        visit_time = st.time_input("방문 시간", value=datetime.strptime("10:00", "%H:%M").time())
    with col_place:
        place_name = st.text_input("장소 / 활동 명칭", placeholder="예: 안목해변 카페거리, 경포호 자전거 타기")
    with col_cost:
        item_cost = st.number_input("예상 비용 (원)", min_value=0, value=10000, step=1000)
        
    memo = st.text_input("메모 / 팁", placeholder="예: 창가 자리 예약 필수, 주차장 무료")
    
    add_btn = st.button("📌 일정에 추가하기")
    
    if add_btn:
        if place_name.strip() == "":
            st.warning("장소 이름을 입력해주세요!")
        else:
            st.session_state.itinerary.append({
                "일차": day_option,
                "시간": visit_time.strftime("%H:%M"),
                "장소": place_name,
                "예상비용": item_cost,
                "메모": memo,
                "목적지": st.session_state.selected_sigungu['이름']
            })
            st.toast("일정이 성공적으로 추가되었습니다!", icon="✅")

# -----------------------------------------------------------------------------
# 6. 작성된 여행 계획표 종합 및 예산 계산기
# -----------------------------------------------------------------------------
st.subheader("3️⃣ 내 여행 계획표 한눈에 보기")

if len(st.session_state.itinerary) == 0:
    st.info("아직 추가된 세부 일정이 없습니다. 위에서 장소를 입력하고 '일정에 추가하기'를 눌러보세요!")
else:
    df_plan = pd.DataFrame(st.session_state.itinerary)
    
    # 일차 및 시간 순으로 정렬
    df_plan = df_plan.sort_values(by=["일차", "시간"]).reset_index(drop=True)
    
    # 예산 현황 요약
    total_spent = df_plan["예상비용"].sum()
    remain_budget = budget - total_spent
    
    metric_col1, metric_col2, metric_col3 = st.columns(3)
    metric_col1.metric("목표 예산", f"{budget:,} 원")
    metric_col2.metric("총 예정 지출", f"{total_spent:,} 원")
    metric_col3.metric("남은 예산", f"{remain_budget:,} 원", delta_color="normal")
    
    # 일자별 탭으로 나누어 보여주기
    day_tabs = st.tabs([f"{i+1}일차" for i in range(total_days)])
    
    for idx, tab_name in enumerate(day_tabs):
        current_day_str = f"{idx+1}일차"
        with tab_name:
            day_data = df_plan[df_plan["일차"] == current_day_str]
            if day_data.empty:
                st.write("등록된 일정이 없습니다.")
            else:
                for index, row in day_data.iterrows():
                    st.markdown(f"**⏰ {row['시간']} | {row['장소']}** (`{row['목적지']}`)")
                    st.write(f"- 예상 비용: `{row['예상비용']:,}원` | 메모: {row['메모']}")
                    st.markdown("---")
    
    # 전체 표 형식으로 보기
    st.markdown("#### 📋 전체 일정표")
    st.dataframe(df_plan, use_container_width=True)
    
    # 관리 기능 (삭제 및 다운로드)
    col_dl, col_del = st.columns([1, 1])
    with col_dl:
        # CSV 다운로드 버튼
        csv_data = df_plan.to_csv(index=False).encode('utf-8-sig')
        st.download_button(
            label="📥 여행 계획표 다운로드 (CSV)",
            data=csv_data,
            file_name=f"{trip_title}_여행계획.csv",
            mime="text/csv"
        )
    with col_del:
        if st.button("🗑️ 전체 일정 초기화"):
            st.session_state.itinerary = []
            st.rerun()
