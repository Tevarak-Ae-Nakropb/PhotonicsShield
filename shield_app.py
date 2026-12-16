import streamlit as st
import pandas as pd
import numpy as np
from satellite_ogs_engine import PhotonicsShieldEngine

st.set_page_config(
    page_title="PhotonicsShield™ Space-to-Ground Quantum Security",
    page_icon="🛰️",
    layout="wide"
)

if "shield_auth" not in st.session_state:
    st.session_state.shield_auth = False

if not st.session_state.shield_auth:
    st.markdown("## 🛡️ PhotonicsShield™ Enterprise Portal")
    st.info("แพลตฟอร์มจำลองการสื่อสารควอนตัมผ่านดาวเทียม (Satellite QKD) และระบบความปลอดภัย Data Center ยุคหลังควอนตัม")
    key_input = st.text_input("Enterprise Access Key", type="password", placeholder="••••••••••")
    if st.button("เข้าสู่ระบบ (Login)", type="primary"):
        if key_input == "quantum2026":
            st.session_state.shield_auth = True
            st.rerun()
        else:
            st.error("❌ รหัสผ่านไม่ถูกต้อง")
    st.stop()

with st.sidebar:
    st.header("🔭 Optical Ground Station (OGS)")
    station_preset = st.selectbox(
        "เลือกสถานีภาคพื้นดินในประเทศไทย",
        [
            "Chiang Mai OGS — Doi Inthanon (2.4m Telescope)",
            "Chiang Mai OGS — Mae Rim Sirindhorn Park (0.7m Telescope)",
            "Sriracha Space Teleport — Chonburi (1.0m OGS)",
            "Songkhla Regional Observatory (0.7m Telescope)"
        ]
    )

    if "2.4m" in station_preset:
        default_d = 2.4
    elif "1.0m" in station_preset:
        default_d = 1.0
    else:
        default_d = 0.7

    telescope_d = st.slider("ขนาดหน้ากล้องโทรทรรศน์ (เมตร)", 0.4, 3.0, default_d, step=0.1)
    sat_altitude = st.slider("ความสูงวงโคจรดาวเทียม LEO (กม.)", 400.0, 1200.0, 550.0, step=50.0)
    wavelength = st.selectbox("ความยาวคลื่นเลเซอร์ควอนตัม (nm)", [810.0, 850.0, 1550.0], index=0)

    st.divider()
    st.markdown("""
    **Full 11-Lab Ecosystem:**
    - 🛰️ **Space:** Link Budget, Pass, Constellation
    - 🔭 **Optics:** Adaptive Optics & Daytime Filter
    - 🔐 **Cyber:** PQC, Eavesdrop, QRNG, ETSI API
    """)
    if st.button("ออกจากระบบ (Logout)"):
        st.session_state.shield_auth = False
        st.rerun()

engine = PhotonicsShieldEngine(
    station_name=station_preset,
    telescope_diameter_m=telescope_d,
    altitude_km=sat_altitude,
    wavelength_nm=wavelength
)

st.title("🛰️ PhotonicsShield™ Space-to-Ground Quantum-Safe Orchestrator")
st.caption("Full 11-Lab Enterprise Suite: Satellite QKD, Daytime Optics, QRNG, ETSI API & Data Center Defense")

tabs = st.tabs([
    "📡 1. Link Budget",
    "🌍 2. Orbital Pass",
    "🔭 3. Adaptive Optics",
    "🔐 4. PQC & N8N Audit",
    "🌐 5. Space-to-Fiber",
    "🕵️ 6. Eavesdrop Lab",
    "💼 7. Enterprise ROI",
    "🛰️ 8. Constellation SLA",
    "☀️ 9. Daytime QKD",
    "🎲 10. QRNG Entropy",
    "⚡ 11. ETSI 014 API"
])

with tabs[0]:
    st.subheader("📡 Satellite-to-Ground Quantum Link Budget Analyzer")
    c1, c2, c3 = st.columns(3)
    el_deg = c1.slider("มุมเงยของดาวเทียมเหนือขอบฟ้า (°)", 15.0, 90.0, 60.0, step=5.0)
    weather_cond = c2.selectbox("สภาพชั้นบรรยากาศเหนือสถานี", ["Clear (ท้องฟ้าโปร่ง)", "Hazy / PM2.5 (ฝุ่นละออง)", "Thin Cloud (เมฆบาง)"])
    ao_enabled = c3.toggle("เปิดใช้งาน Adaptive Optics / Wavefront Sensing", value=True)
    if st.button("คำนวณ Link Budget", type="primary"):
        res = engine.simulate_single_point(elevation_deg=el_deg, weather=weather_cond, adaptive_optics=ao_enabled)
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("ระยะทางแนวเฉียง", f"{res['slant_range_km']} km", f"Spot Ø {res['spot_diameter_m']} m")
        m2.metric("Channel Loss รวม", f"{res['total_loss_dB']} dB")
        m3.metric("QBER", f"{res['qber_pct']}%", "เกณฑ์ปลอดภัย < 11%")
        m4.metric("Secure Key Rate", f"{res['secure_key_rate_kbps']} kbps", f"{res['aes256_keys_per_sec']} AES-256 keys/s")

with tabs[1]:
    st.subheader("🌍 Full LEO Satellite Pass Trajectory & Key Pool Harvest")
    p1, p2, p3 = st.columns(3)
    max_el = p1.slider("มุมเงยสูงสุด (°)", 30.0, 90.0, 75.0, step=5.0)
    duration_s = p2.slider("ระยะเวลาที่ผ่านเหนือสถานี (วินาที)", 240, 720, 480, step=60)
    pass_weather = p3.selectbox("สภาพอากาศระหว่างโคจรผ่าน", ["Clear (ท้องฟ้าโปร่ง)", "Hazy / PM2.5 (ฝุ่นละออง)", "Thin Cloud (เมฆบาง)"], key="pass_w")
    if st.button("จำลองรอบการโคจร", type="primary"):
        pass_res = engine.simulate_full_orbital_pass(max_elevation_deg=max_el, pass_duration_sec=duration_s, weather=pass_weather, adaptive_optics=True)
        st.session_state["last_peak_kbps"] = pass_res["peak_key_rate_kbps"]
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("ปริมาณคีย์รวมต่อ 1 Pass", f"{pass_res['total_secure_kbits']} kbits", f"{pass_res['total_secure_KB']} KB")
        k2.metric("จำนวนกุญแจ AES-256", f"{pass_res['total_aes256_keys_generated']:,} Keys")
        k3.metric("ความเร็วสูงสุด", f"{pass_res['peak_key_rate_kbps']} kbps")
        k4.metric("QBER ต่ำสุด", f"{pass_res['min_qber_pct']}%")
        st.line_chart(pass_res["trajectory_df"].set_index("time_sec")[["secure_key_rate_kbps"]], use_container_width=True)

with tabs[2]:
    st.subheader("🔭 Adaptive Optics (Wavefront Sensing) Impact Comparison")
    comp_weather = st.selectbox("เลือกสภาวะชั้นบรรยากาศ", ["Clear (ท้องฟ้าโปร่ง)", "Hazy / PM2.5 (ฝุ่นละออง)", "Thin Cloud (เมฆบาง)"], index=1)
    comp_rows = []
    for ang in [20, 30, 45, 60, 75, 90]:
        r_on = engine.simulate_single_point(ang, weather=comp_weather, adaptive_optics=True)
        r_off = engine.simulate_single_point(ang, weather=comp_weather, adaptive_optics=False)
        comp_rows.append({"Elevation (°)": ang, "WITH AO (kbps)": r_on["secure_key_rate_kbps"], "WITHOUT AO (kbps)": r_off["secure_key_rate_kbps"], "QBER WITH AO (%)": r_on["qber_pct"], "QBER WITHOUT AO (%)": r_off["qber_pct"]})
    df_comp = pd.DataFrame(comp_rows)
    st.bar_chart(df_comp.set_index("Elevation (°)")[["WITH AO (kbps)", "WITHOUT AO (kbps)"]], use_container_width=True)

with tabs[3]:
    st.subheader("🔐 Data Center Cryptographic Discovery & N8N Hook")
    default_assets = [
        {"name": "PhotonicsCure-DrugFormula-Vault", "domain": "Pharma R&D (IP)", "encryption": "RSA-2048", "data_shelf_life_years": 20},
        {"name": "Hospital-Genomic-Database-TH", "domain": "Healthcare / Precision Rx", "encryption": "ECDSA-P256", "data_shelf_life_years": 50},
        {"name": "Core-Banking-SWIFT-Gateway", "domain": "Financial Settlement", "encryption": "RSA-4096", "data_shelf_life_years": 15},
        {"name": "Telco-QKD-KMS-Tunnel-01", "domain": "Quantum-Safe Backbone", "encryption": "ML-KEM-768 + QKD", "data_shelf_life_years": 30}
    ]
    qkd_pool = st.session_state.get("last_peak_kbps", 48.5)
    if st.button("สแกนความเสี่ยงควอนตัม", type="primary"):
        audit = engine.scan_datacenter_pqc_readiness(default_assets, qkd_available_kbps=qkd_pool)
        st.dataframe(audit["audit_df"], use_container_width=True)
        st.json(audit["n8n_webhook_payload"])

with tabs[4]:
    st.subheader("🌐 Hybrid Space-to-Fiber Quantum Relay")
    f1, f2, f3 = st.columns(3)
    sat_in_kbps = f1.number_input("อัตราคีย์จากดาวเทียม (kbps)", 5.0, 500.0, float(st.session_state.get("last_peak_kbps", 48.5)))
    fiber_dist = f2.slider("ระยะทางสายไฟเบอร์ถึง Data Center (กม.)", 5.0, 200.0, 80.0, step=5.0)
    use_relay = f3.toggle("เปิดใช้ Trusted KMS Relay ทุก 40 กม.", value=True)
    if st.button("คำนวณท่อส่ง Space-to-Fiber", type="primary"):
        hyb = engine.simulate_space_to_fiber_hybrid(sat_key_rate_kbps=sat_in_kbps, fiber_distance_km=fiber_dist, use_trusted_relay=use_relay)
        st.metric("อัตราคีย์ที่ส่งถึง Data Center", f"{hyb['delivered_key_rate_kbps']} kbps", hyb["architecture"])

with tabs[5]:
    st.subheader("🕵️ Quantum Eavesdropping & Decoy-State Detector")
    eve_pct = st.slider("สัดส่วนการแอบดักวัดสัญญาณของแฮกเกอร์ (% Intercept)", 0, 100, 0, step=5)
    atk = engine.simulate_eavesdropping_attack(intercept_ratio_pct=eve_pct)
    a1, a2 = st.columns(2)
    a1.metric("ค่า QBER ที่ตรวจวัดได้", f"{atk['measured_qber_pct']}%", "เกณฑ์เตือนภัย > 11%")
    a2.metric("อัตราส่วน Decoy / Signal Yield", f"{atk['decoy_to_signal_ratio']}")
    if atk["is_compromised"]:
        st.error(atk["security_status"])
    else:
        st.success(atk["security_status"])

with tabs[6]:
    st.subheader("💼 Enterprise ROI & HNDL Risk Calculator")
    r1, r2, r3 = st.columns(3)
    breach_val = r1.number_input("มูลค่าความเสียหายหากข้อมูลรั่วไหล (ล้านบาท)", 10.0, 2000.0, 250.0, step=10.0)
    hndl_prob = r2.slider("โอกาสเกิดภัยคุกคาม HNDL (%)", 5, 80, 30, step=5)
    sub_cost = r3.number_input("ค่าเช่าบริการ Quantum-Safe Cloud/ปี (ล้านบาท)", 0.5, 50.0, 2.4, step=0.2)
    roi = engine.calculate_enterprise_roi(breach_cost_million_thb=breach_val, hndl_probability_pct=hndl_prob, annual_qkd_subscription_thb=sub_cost)
    st.metric("ผลตอบแทนการป้องกันความเสี่ยง (ROI)", roi["roi_multiple"], f"ป้องกันความเสี่ยงสุทธิ {roi['net_value_protected_m_thb']} ล้านบาท/ปี")

with tabs[7]:
    st.subheader("🛰️ Multi-Constellation Handover & 24-Hour Key Buffer SLA")
    st.write("จำลองปริมาณกุญแจควอนตัมสำรองในคลัง Data Center ตลอด 24 ชั่วโมง เมื่อมีกลุ่มดาวเทียมหลายดวงผลัดกันส่งสัญญาณ")
    c_sat1, c_sat2 = st.columns(2)
    n_sats = c_sat1.slider("จำนวนดาวเทียมในกลุ่ม (Constellation Satellites)", 1, 12, 6)
    dc_rate = c_sat2.slider("อัตราการใช้คีย์ของ Data Center (kbps)", 1.0, 50.0, 8.0, step=1.0)
    const_res = engine.simulate_constellation_handover(num_satellites=n_sats, datacenter_consumption_kbps=dc_rate)
    st.metric("สถานะความต่อเนื่องบริการ (SLA)", const_res["sla_status"], f"Buffer ต่ำสุด {const_res['min_buffer_mbits']} Mbits")
    st.area_chart(const_res["schedule_df"].set_index("Hour (UTC+7)")[["Key Pool Buffer (Mbits)"]], use_container_width=True)

with tabs[8]:
    st.subheader("☀️ Daytime Quantum Communication & Stray Light Filter Lab")
    st.write("ทดสอบความสามารถในการยิงกุญแจควอนตัมในช่วงเวลากลางวันด้วยตัวกรองความยาวคลื่นแคบพิเศษ (Ultra-narrowband Filter)")
    d1, d2 = st.columns(2)
    tod = d1.selectbox("ช่วงเวลาปฏิบัติการ", ["Night (กลางคืนไร้แสงจันทร์)", "Twilight (ช่วงพลบค่ำ/เช้ามืด)", "Daylight (กลางวัน 12:00 น.)"], index=2)
    fw_pm = d2.slider("ความกว้างแถบกรองแสง Optical Filter (picometers - pm)", 2.0, 100.0, 10.0, step=2.0)
    day_res = engine.simulate_daytime_qkd(time_of_day=tod, filter_bandwidth_pm=fw_pm)
    st.metric("ค่า QBER ท่ามกลางแสงรบกวน", f"{day_res['daytime_qber_pct']}%", day_res["verdict"])

with tabs[9]:
    st.subheader("🎲 Quantum Random Number Generator (QRNG) Entropy Audit")
    st.write("ตรวจสอบคุณภาพความสุ่มของบิตกุญแจควอนตัมตามมาตรฐาน NIST SP 800-22 ก่อนนำไปเข้ารหัสข้อมูล")
    bias_val = st.slider("สัดส่วนความสมดุลของตัวตรวจจับโฟตอน 0/1 (%)", 45.0, 55.0, 50.2, step=0.1)
    qrng_res = engine.audit_qrng_entropy(detector_bias_pct=bias_val)
    q1, q2 = st.columns(2)
    q1.metric("Shannon Min-Entropy", f"{qrng_res['shannon_min_entropy']} bits/bit", f"สัดส่วนเลข 1 = {qrng_res['ones_percentage']}%")
    q2.metric("ผลการรับรองมาตรฐาน NIST", qrng_res["nist_sp800_22_status"])

with tabs[10]:
    st.subheader("⚡ ETSI GS QKD 014 Live Key Delivery API Simulator")
    st.write("จำลองแพ็กเก็ตมาตรฐานสากล ETSI GS QKD 014 สำหรับส่งกุญแจเข้ารหัส AES-256 เข้าสู่ระบบเครือข่าย Data Center หรือ N8N")
    if st.button("สร้างกุญแจควอนตัมและส่งออกแพ็กเก็ต ETSI 014 (Generate QKD Key Packet)", type="primary"):
        pkt = engine.generate_etsi_qkd_014_response(master_sae_id="OGS-THAILAND-01", slave_sae_id="DATACENTER-BKK-01")
        st.success("✅ สร้างกุญแจควอนตัมขนาด 256-bit สำเร็จ พร้อมส่งเข้าสู่ระบบ IPsec / MACsec")
        st.json(pkt)
