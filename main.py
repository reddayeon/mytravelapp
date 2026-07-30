import streamlit as st
import pandas as pd
import requests
import plotly.express as px
import random

# -----------------------------------------------------------------------------
# 1. 스트림릿 페이지 기본 설정
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="🎨 맞춤형 여행지 추천 서비스",
    page_icon="✈️",
    layout="wide"
)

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

# GeoJSON의 모든 시군구 코드와 이름 정보 추출
sigungu_features = geojson_data['features']
all_sigungu_list = []
for f in sigungu_features:
    props = f['properties']
    all_sigungu_list.append({
        '코드': props['코드'],
        '시도': props['시도'],
        '시군구': props['시군구']
    })
df_base = pd.DataFrame(all_sigungu_list)

# -----------------------------------------------------------------------------
# 3. 주요 추천 대상 여행지 데이터베이스 (샘플 코스 포함)
# -----------------------------------------------------------------------------
# 시군구 5자리 코드와 일치하는 대표 여행지 모음
DESTINATIONS = {
    "42150": {  # 강원 강릉시
        "시도": "강원특별자치도", "시군구": "강릉시", "이름": "강원 강릉시",
        "tag": ["힐링", "바다", "식도락", "감성"],
        "course": ["1일차: 안목해변 커피거리 ☕ ➔ 경포호 자전거 라이딩 🚴 ➔ 초당순두부 마을 점심 🍲",
                   "2일차: 하슬라아트월드 감성 전시 🎨 ➔ 주문진 방파제 산책 🌊"]
    },
    "47130": {  # 경북 경주시
        "시도": "경상북도", "시군구": "경주시", "이름": "경북 경주시",
        "tag": ["역사", "문화", "산책", "가족", "연인"],
        "course": ["1일차: 황리단길 카페거리 & 길거리 음식 🍡 ➔ 대릉원 산책 🌳 ➔ 동궁과 월지 야경 🌙",
                   "2일차: 불국사 & 석굴암 투어 ⛩️ ➔ 보문관광단지 호수 산책 🌸"]
    },
    "50110": {  # 제주 제주시
        "시도": "제주특별자치도", "시군구": "제주시", "이름": "제주 제주시",
        "tag": ["자연", "액티비티", "드라이브", "바다"],
        "course": ["1일차: 애월 해안도로 드라이브 🚗 ➔ 협재해수욕장 석양 감상 🌅 ➔ 흑돼지 구이 저녁 🥩",
                   "2일차: 함덕해변 카페거리 🍹 ➔ 비자림 힐링 숲길 거닐기 🌲"]
    },
    "48120": {  # 경남 창원시 (거제시로 대체 또는 거제 48310)
        "시도": "경상남도", "시군구": "거제시", "이름": "경남 거제시",
        "tag": ["바다", "힐링", "자연", "드라이브"],
        "course": ["1일차: 바람의 언덕 🍃 ➔ 신선대 해안 절경 감상 🌊 ➔ 구조라 해수욕장",
                   "2일차: 외도 보타니아 유람선 투어 🚢 ➔ 해금강 관광"]
    },
    "41820": {  # 경기 가평군
        "시도": "경기도", "시군구": "가평군", "이름": "경기 가평군",
        "tag": ["액티비티", "휴식", "친구", "자연"],
        "course": ["1일차: 남이섬 산책 🍁 ➔ 수상 레저 체험 🌊 ➔ 바베큐 파티 🍖",
                   "2일차: 아침고요수목원 산책 🌸 ➔ 예쁜 뷰 카페 방문 ☕"]
    },
    "44130": {  # 충남 천안시 -> 충남 태안군(44820)
        "시도": "충청남도", "시군구": "태안군", "이름": "충남 태안군",
        "tag": ["바다", "캠핑", "석양", "가족"],
        "course": ["1일차: 꽃지해수욕장 할미·할아비바위 석양 🌇 ➔ 안면도 수목원 🌲 ➔ 대하/꽃게 구이 🦀",
                   "2일차: 신두리 해안사구 탐방 🏜️ ➔ 만리포 해수욕장"]
    },
    "30110": {  # 부산 해운대구
        "시도": "부산광역시", "시군구": "해운대구", "이름": "부산 해운대구",
        "tag": ["야경", "도시", "바다", "식도락", "연인"],
        "course": ["1일차: 해운대 해변 열차 타기 🚃 ➔ 청사포 다릿돌전망대 🌉 ➔ 더베이101 야경 🌃",
                   "2일차: 센텀시티 미술관 관람 🏛️ ➔ 해운대 암소갈비 점심 🥩"]
    },
    "45110": {  # 전북 전주시
        "시도": "전라북도", "시군구": "전주시", "이름": "전북 전주시",
        "tag": ["한옥", "식도락", "문화", "체험"],
        "course": ["1일차: 전주한옥마을 한복 체험 👘 ➔ 경기전 산책 🎋 ➔ 전주 비빔밥 & 막걸리 골목 🍶",
                   "2일차: 덕진공원 연못 산책 🪷 ➔ 객리단길 감성 카페 ☕"]
    }
}

# -----------------------------------------------------------------------------
# 4. 사이드바 - 사용자 맞춤 요소 입력
# -----------------------------------------------------------------------------
st.sidebar.title("🎯 내 맞춤 여행 스타일")
st.sidebar.markdown("나에게 딱 맞는 여행지를 찾아보세요!")

# 1) MBTI 선택
mbti = st.sidebar.selectbox(
    "1. 당신의 MBTI는?",
    ["INTJ", "INTP", "ENTJ", "ENTP", "INFJ", "INFP", "ENFJ", "ENFP",
     "ISTJ", "ISFJ", "ESTJ", "ESFJ", "ISTP", "ISFP", "ESTP", "ESFP"]
)

# 2) 여행 성격/스타일 선택
travel_style = st.sidebar.radio(
    "2. 어떤 스타일의 여행을 선호하시나요?",
    ["✨ 여유로운 힐링과 휴식", "📸 감성 카페와 맛집 탐방", "🏞️ 자연과 함께하는 힐링", "🏄 액티비티와 스릴", "🏛️ 역사와 문화 체험"]
)

# 3) 동행자 선택
companion = st.sidebar.selectbox(
    "3. 누구와 함께 떠나시나요?",
    ["👨‍👩‍👧‍👦 가족", "👩‍❤️‍👨 연인", "🧑‍🤝‍🧑 친구", "👤 나 홀로 여행"]
)

# 4) 계절 선택
season = st.sidebar.select_slider(
    "4. 떠나고 싶은 계절은?",
    options=["🌸 봄", "🌊 여름", "🍁 가을", "❄️ 겨울"]
)

# 5) 인원 수 입력
headcount = st.sidebar.number_input("5. 여행 인원 수 (명)", min_value=1, max_value=20, value=2)

# 추천받기 버튼
submit_btn = st.sidebar.button("🚀 맞춤 여행지 추천받기", use_container_width=True)

# -----------------------------------------------------------------------------
# 5. 추천 로직 및 결과 계산
# -----------------------------------------------------------------------------
st.title("🗺️ 여행 스타일 맞춤 추천 여행지 지도")
st.markdown("선택하신 조건에 맞춰 전국 시군구 중 **가장 잘 어울리는 여행지**를 지도에 강조해 드립니다.")
st.divider()

# MBTI 성향에 따른 기본 추천 코드 매핑
mbti_first_char = mbti[0]  # E or I
mbti_last_char = mbti[3]   # J or P

# 조건에 맞춰 1~2개 시군구 코드를 선정하는 단순 매핑 함수
def get_recommendation(mbti, style, companion, season):
    # 기본 후보군
    codes = list(DESTINATIONS.keys())
    
    # 성향에 따라 가중치 정렬 (간단한 규칙)
    if "힐링" in style or "자연" in style:
        selected_code = "50110" if "여름" in season else "42150"  # 제주 or 강릉
    elif "맛집" in style or "문화" in style:
        selected_code = "45110" if mbti_first_char == 'I' else "30110"  # 전주 or 부산
    elif "액티비티" in style:
        selected_code = "41820"  # 가평
    else:
        selected_code = "47130"  # 경주
        
    # 연인/친구 등에 따라 보조 추천지 추가
    sub_code = "44820" if companion == "👨‍👩‍👧‍👦 가족" else "48310"
    
    return selected_code, sub_code

rec_main_code, rec_sub_code = get_recommendation(mbti, travel_style, companion, season)

# 데이터프레임에 추천 결과 표시용 열 추가
df_base['구분'] = '기타 지역'
df_base['선택 여부'] = 0

# 메인 추천지와 서브 추천지 강조
df_base.loc[df_base['코드'] == rec_main_code, '구분'] = '🌟 메인 추천 여행지'
df_base.loc[df_base['코드'] == rec_main_code, '선택 여부'] = 2

df_base.loc[df_base['코드'] == rec_sub_code, '구분'] = '✨ 서브 추천 여행지'
df_base.loc[df_base['코드'] == rec_sub_code, '선택 여부'] = 1

# -----------------------------------------------------------------------------
# 6. 지도 시각화 (Plotly Choropleth Mapbox)
# -----------------------------------------------------------------------------
# 범주별 색상 설정 (배경 타일 없이 강조)
color_discrete_map = {
    '🌟 메인 추천 여행지': '#FF3B30',  # 진한 빨강
    '✨ 서브 추천 여행지': '#FF9500',  # 주황색
    '기타 지역': '#E5E5EA'            # 연한 회색 (경계선 위주)
}

fig = px.choropleth_mapbox(
    df_base,
    geojson=geojson_data,
    locations='코드',                  # 데이터 매칭 키
    featureidkey='properties.코드',   # GeoJSON 매칭 키 (5자리 코드)
    color='구분',                      # 추천 상태에 따른 색상 구분
    color_discrete_map=color_discrete_map,
    center={"lat": 35.8, "lon": 127.8},# 한국 중심 좌표
    zoom=6.2,                         # 지도 확대 비율
    mapbox_style="white-bg",         # 배경 지도 타일 없이 경계선만 표기
    hover_name='시군구',              # 마우스 오버 시 시군구 이름 표시
    hover_data={
        '코드': False,
        '시도': True,
        '구분': True
    },
    labels={'시도': '시/도', '구분': '추천 구분'}
)

# 지도 레이아웃 조정
fig.update_layout(
    margin={"r": 0, "t": 10, "l": 0, "b": 10},
    legend_title_text='<b>추천 지도 범례</b>',
    legend=dict(
        yanchor="top",
        y=0.98,
        xanchor="left",
        x=0.01,
        bgcolor="rgba(255, 255, 255, 0.9)"
    )
)

# 경계선 스타일링
fig.update_traces(
    marker_line_width=0.8,
    marker_line_color="#A1A1A6"
)

# 지도 그리기
st.plotly_chart(fig, use_container_width=True)

st.divider()

# -----------------------------------------------------------------------------
# 7. 지도 아래 추천 여행지 및 코스 상세 설명
# -----------------------------------------------------------------------------
main_info = DESTINATIONS.get(rec_main_code, {
    "이름": "강원 강릉시", "course": ["안목해변 산책 ☕ ➔ 경포호수 🚴"], "tag": ["힐링"]
})
sub_info = DESTINATIONS.get(rec_sub_code, {
    "이름": "경북 경주시", "course": ["황리단길 🍡 ➔ 동궁과 월지 🌙"], "tag": ["문화"]
})

st.subheader("🎯 선택하신 스타일 기준 맞춤 추천 결과")

# 사용자 선택 요약 안내
st.info(f"💡 **입력하신 조건:** `{mbti}` | `{travel_style}` | `{companion}` | `{season}` | `{headcount}명`")

col1, col2 = st.columns(2)

with col1:
    st.markdown(f"### 🌟 [메인 추천] {main_info['이름']}")
    st.markdown(f"**테마 태그:** `{'`, `'.join(main_info['tag'])}`")
    st.markdown("#### 🗺️ 추천 여행 코스")
    for step in main_info['course']:
        st.write(f"- {step}")

with col2:
    st.markdown(f"### ✨ [서브 추천] {sub_info['이름']}")
    st.markdown(f"**테마 태그:** `{'`, `'.join(sub_info['tag'])}`")
    st.markdown("#### 🗺️ 추천 여행 코스")
    for step in sub_info['course']:
        st.write(f"- {step}")

# 팁 안내
st.write("")
st.caption("💡 지도의 추천 지역에 마우스를 올리면 해당 시군구의 정확한 시도 및 명칭을 확인하실 수 있습니다.")
