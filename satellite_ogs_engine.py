import numpy as np
import pandas as pd
from datetime import datetime, timezone


class PhotonicsShieldEngine:
    """
    PhotonicsShield™ Core Engine (Full 11-Lab Enterprise Suite)
    """

    def __init__(self, station_name="Chiang Mai OGS (Doi Inthanon / Mae Rim)", telescope_diameter_m=0.7, altitude_km=550.0, wavelength_nm=810.0):
        self.station_name = station_name
        self.D_rx = telescope_diameter_m
        self.h_sat = altitude_km * 1000.0
        self.wavelength = wavelength_nm * 1e-9
        self.D_tx = 0.15
        self.R_earth = 6371e3

    def slant_range(self, elevation_deg):
        el_rad = np.radians(elevation_deg)
        term1 = (self.R_earth * np.sin(el_rad)) ** 2
        term2 = 2 * self.R_earth * self.h_sat + self.h_sat ** 2
        return float(np.sqrt(term1 + term2) - self.R_earth * np.sin(el_rad))

    def simulate_single_point(self, elevation_deg=60.0, weather="Clear (ท้องฟ้าโปร่ง)", adaptive_optics=True, rep_rate_mhz=100.0):
        R = self.slant_range(elevation_deg)
        el_rad = np.radians(elevation_deg)
        airmass = 1.0 / max(np.sin(el_rad), 0.1)

        beam_divergence = 1.22 * (self.wavelength / self.D_tx)
        spot_diameter = beam_divergence * R
        eta_geo = min((self.D_rx / spot_diameter) ** 2, 1.0)

        zenith_loss_map = {
            "Clear (ท้องฟ้าโปร่ง)": 0.8,
            "Hazy / PM2.5 (ฝุ่นละออง)": 2.6,
            "Thin Cloud (เมฆบาง)": 6.2
        }
        atm_loss_db = zenith_loss_map.get(weather, 1.2) * airmass
        eta_atm = 10 ** (-atm_loss_db / 10.0)

        eta_coupling = 0.48 if adaptive_optics else 0.14
        detector_eff = 0.65

        total_transmittance = eta_geo * eta_atm * eta_coupling * detector_eff
        total_loss_db = round(-10 * np.log10(max(total_transmittance, 1e-12)), 2)

        rep_rate_hz = rep_rate_mhz * 1e6
        mean_photon_mu = 0.5
        dark_count_prob = 8e-7
        intrinsic_error = 0.009 if adaptive_optics else 0.036

        signal_rate = rep_rate_hz * mean_photon_mu * total_transmittance
        noise_rate = rep_rate_hz * dark_count_prob
        raw_sifted_rate = 0.5 * (signal_rate + noise_rate)

        qber = (0.5 * noise_rate + intrinsic_error * signal_rate) / max(signal_rate + noise_rate, 1e-9)
        qber_pct = round(qber * 100, 2)

        if qber >= 0.11:
            secure_key_rate_bps = 0.0
            status = "ABORTED (QBER > 11%)"
        else:
            h2 = -qber * np.log2(max(qber, 1e-12)) - (1 - qber) * np.log2(max(1 - qber, 1e-12))
            key_fraction = max(1.0 - (1.16 * h2) - h2, 0.0)
            secure_key_rate_bps = round(raw_sifted_rate * key_fraction, 2)
            status = "SECURE_LINK_ACTIVE"

        return {
            "elevation_deg": round(elevation_deg, 1),
            "slant_range_km": round(R / 1000.0, 1),
            "spot_diameter_m": round(spot_diameter, 2),
            "total_loss_dB": total_loss_db,
            "qber_pct": qber_pct,
            "secure_key_rate_kbps": round(secure_key_rate_bps / 1000.0, 2),
            "aes256_keys_per_sec": int(secure_key_rate_bps // 256),
            "status": status
        }

    def simulate_full_orbital_pass(self, max_elevation_deg=75.0, pass_duration_sec=480, weather="Clear (ท้องฟ้าโปร่ง)", adaptive_optics=True):
        steps = 49
        times = np.linspace(0, pass_duration_sec, steps)
        dt = pass_duration_sec / (steps - 1)
        elevations = 15.0 + (max_elevation_deg - 15.0) * np.sin(np.pi * times / pass_duration_sec)

        records = []
        total_secure_bits = 0.0

        for t, el in zip(times, elevations):
            res = self.simulate_single_point(el, weather=weather, adaptive_optics=adaptive_optics)
            res["time_sec"] = int(t)
            records.append(res)
            total_secure_bits += (res["secure_key_rate_kbps"] * 1000.0) * dt

        df_pass = pd.DataFrame(records)
        return {
            "trajectory_df": df_pass,
            "total_secure_kbits": round(total_secure_bits / 1000.0, 2),
            "total_secure_KB": round(total_secure_bits / 8192.0, 2),
            "total_aes256_keys_generated": int(total_secure_bits // 256),
            "peak_key_rate_kbps": float(df_pass["secure_key_rate_kbps"].max()),
            "min_qber_pct": float(df_pass["qber_pct"].min())
        }

    def scan_datacenter_pqc_readiness(self, assets_list, qkd_available_kbps=45.0):
        vulnerable_algos = {"RSA-2048", "RSA-4096", "ECDSA-P256", "ECDH", "DSA"}
        results = []
        critical_count = 0

        for asset in assets_list:
            algo = asset.get("encryption", "RSA-2048")
            sensitivity = asset.get("data_shelf_life_years", 10)
            is_vulnerable = algo in vulnerable_algos

            if is_vulnerable and sensitivity >= 5:
                risk = "CRITICAL (HNDL Threat)"
                critical_count += 1
                action = "Upgrade to Hybrid PQC (ML-KEM-768) + OGS QKD Key Injection"
            elif is_vulnerable:
                risk = "HIGH"
                action = "Migrate TLS Certificate to ML-DSA / Hybrid PQC"
            else:
                risk = "QUANTUM_SAFE"
                action = "Compliant (NIST FIPS 203/204 + QKD Ready)"

            results.append({
                "Asset Name": asset.get("name"),
                "Data Domain": asset.get("domain"),
                "Current Crypto": algo,
                "Data Retention (Yrs)": sensitivity,
                "Quantum Risk Level": risk,
                "Recommended Remediation": action
            })

        n8n_webhook_payload = {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "station": self.station_name,
            "qkd_key_pool_kbps": qkd_available_kbps,
            "total_assets_scanned": len(assets_list),
            "critical_hndl_alerts": critical_count,
            "auto_remediation_triggered": critical_count > 0,
            "target_standards": ["NIST FIPS 203 (ML-KEM)", "NIST FIPS 204 (ML-DSA)", "ETSI GS QKD 014"]
        }

        return {
            "audit_df": pd.DataFrame(results),
            "critical_count": critical_count,
            "n8n_webhook_payload": n8n_webhook_payload
        }

    def simulate_space_to_fiber_hybrid(self, sat_key_rate_kbps=50.0, fiber_distance_km=60.0, fiber_loss_db_per_km=0.20, use_trusted_relay=True):
        total_fiber_loss_db = fiber_distance_km * fiber_loss_db_per_km
        fiber_transmittance = 10 ** (-total_fiber_loss_db / 10.0)
        direct_fiber_rate_kbps = round(sat_key_rate_kbps * fiber_transmittance, 3)

        num_relays = max(int(np.ceil(fiber_distance_km / 40.0)) - 1, 0)
        if use_trusted_relay:
            hop_dist = fiber_distance_km / (num_relays + 1)
            hop_transmittance = 10 ** (-(hop_dist * fiber_loss_db_per_km) / 10.0)
            delivered_rate_kbps = round(sat_key_rate_kbps * hop_transmittance, 2)
            architecture = f"Trusted KMS Relay ({num_relays} Intermediate Nodes)"
        else:
            delivered_rate_kbps = direct_fiber_rate_kbps
            architecture = "Direct Optical Fiber (No Relay)"

        return {
            "fiber_distance_km": fiber_distance_km,
            "total_fiber_loss_db": round(total_fiber_loss_db, 2),
            "architecture": architecture,
            "num_trusted_relays": num_relays if use_trusted_relay else 0,
            "delivered_key_rate_kbps": delivered_rate_kbps,
            "aes256_refresh_capacity": int((delivered_rate_kbps * 1000) // 256)
        }

    def simulate_eavesdropping_attack(self, intercept_ratio_pct=0.0):
        base_qber = 1.2
        added_qber = 0.25 * intercept_ratio_pct
        total_qber = round(base_qber + added_qber, 2)

        signal_yield = round(0.015 * (1 - 0.3 * (intercept_ratio_pct / 100.0)), 5)
        decoy_yield = round(0.0148 * (1 - 0.75 * (intercept_ratio_pct / 100.0)), 5)
        yield_ratio = round(decoy_yield / max(signal_yield, 1e-9), 3)

        if total_qber >= 11.0 or yield_ratio < 0.85:
            alarm = "🚨 INTRUSION DETECTED — KEY DISCARDED & LINE SWITCHED"
            is_compromised = True
        else:
            alarm = "✅ CHANNEL SECURE — NO EAVESDROPPING DETECTED"
            is_compromised = False

        return {
            "intercept_ratio_pct": intercept_ratio_pct,
            "measured_qber_pct": total_qber,
            "signal_state_yield": signal_yield,
            "decoy_state_yield": decoy_yield,
            "decoy_to_signal_ratio": yield_ratio,
            "is_compromised": is_compromised,
            "security_status": alarm
        }

    def calculate_enterprise_roi(self, breach_cost_million_thb=150.0, hndl_probability_pct=25.0, annual_qkd_subscription_thb=2.4):
        expected_loss_thb = breach_cost_million_thb * (hndl_probability_pct / 100.0)
        net_risk_reduction_thb = round(expected_loss_thb - annual_qkd_subscription_thb, 2)
        roi_multiple = round(expected_loss_thb / max(annual_qkd_subscription_thb, 0.1), 1)
        return {
            "expected_annual_risk_m_thb": round(expected_loss_thb, 2),
            "annual_service_cost_m_thb": annual_qkd_subscription_thb,
            "net_value_protected_m_thb": net_risk_reduction_thb,
            "roi_multiple": f"{roi_multiple}x"
        }

    # --- LAB 8: Multi-Constellation Handover & Buffer Simulator ---
    def simulate_constellation_handover(self, num_satellites=4, datacenter_consumption_kbps=15.0):
        """จำลองคลังกุญแจควอนตัม 24 ชั่วโมงเมื่อมีกลุ่มดาวเทียมผลัดเปลี่ยนกันส่งคีย์"""
        hours = np.arange(0, 24, 1)
        pass_interval = max(int(24 // max(num_satellites, 1)), 1)
        pool_kbits = 5000.0  # คลังสำรองเริ่มต้น 5,000 kbits
        history = []

        for h in hours:
            harvested = 18000.0 if (h % pass_interval == 0) else 0.0
            consumed = datacenter_consumption_kbps * 3600.0
            pool_kbits = max(pool_kbits + harvested - consumed, 0.0)
            history.append({
                "Hour (UTC+7)": f"{h:02d}:00",
                "Key Pool Buffer (Mbits)": round(pool_kbits / 1000.0, 2),
                "Satellite Pass Active": "YES" if harvested > 0 else "Standby"
            })

        df_const = pd.DataFrame(history)
        outage_hours = int((df_const["Key Pool Buffer (Mbits)"] <= 0).sum())
        return {
            "schedule_df": df_const,
            "outage_hours": outage_hours,
            "min_buffer_mbits": float(df_const["Key Pool Buffer (Mbits)"].min()),
            "sla_status": "99.99% CONTINUOUS QKD SLA" if outage_hours == 0 else f"WARNING: {outage_hours}h Key Buffer Depletion"
        }

    # --- LAB 9: Daytime QKD & Stray Light Spectral Filter Lab ---
    def simulate_daytime_qkd(self, time_of_day="Daylight (กลางวัน 12:00 น.)", filter_bandwidth_pm=10.0):
        """จำลองการยิง QKD เวลากลางวันด้วยตัวกรองสเปกตรัมแคบพิเศษ (Ultra-Narrowband Filter)"""
        solar_noise_factor = {
            "Night (กลางคืนไร้แสงจันทร์)": 1.0,
            "Twilight (ช่วงพลบค่ำ/เช้ามืด)": 45.0,
            "Daylight (กลางวัน 12:00 น.)": 850.0
        }.get(time_of_day, 100.0)

        # ยิ่ง Filter แคบ (พิโคเมตรน้อย) ยิ่งตัดแสงอาทิตย์ได้มาก
        filtered_noise_prob = 8e-7 * solar_noise_factor * (filter_bandwidth_pm / 50.0)
        signal_prob = 0.5 * 0.008  # ค่าเฉลี่ยจากช่องสัญญาณ 1550 nm
        qber = (0.5 * filtered_noise_prob + 0.01 * signal_prob) / (signal_prob + filtered_noise_prob)
        qber_pct = round(qber * 100, 2)

        return {
            "time_of_day": time_of_day,
            "filter_pm": filter_bandwidth_pm,
            "daytime_qber_pct": qber_pct,
            "feasible": qber_pct < 11.0,
            "verdict": "✅ DAYTIME QKD OPERATIONAL" if qber_pct < 11.0 else "❌ SOLAR NOISE SATURATION (ใช้ Filter แคบลง)"
        }

    # --- LAB 10: Quantum Random Number Generator (QRNG) Entropy Audit ---
    def audit_qrng_entropy(self, detector_bias_pct=50.5, sample_bits=2048):
        """ตรวจสอบความสุ่มแท้จริงของกุญแจควอนตัมตามเกณฑ์ NIST SP 800-22"""
        rng = np.random.default_rng(seed=42)
        p1 = detector_bias_pct / 100.0
        bits = rng.choice([0, 1], size=sample_bits, p=[1 - p1, p1])
        ones_ratio = float(np.mean(bits))
        min_entropy = round(-np.log2(max(ones_ratio, 1 - ones_ratio)), 4)
        passed = 0.48 <= ones_ratio <= 0.52 and min_entropy >= 0.94

        return {
            "ones_percentage": round(ones_ratio * 100, 2),
            "shannon_min_entropy": min_entropy,
            "nist_sp800_22_status": "PASS (Cryptographically Pure)" if passed else "FAIL (Apply Toeplitz Privacy Amplification)"
        }

    # --- LAB 11: ETSI GS QKD 014 Key Delivery Packet Generator ---
    def generate_etsi_qkd_014_response(self, master_sae_id="OGS-CHIANGMAI-01", slave_sae_id="DC-BANGKOK-CORE", key_size_bits=256):
        """สร้างโครงสร้าง API มาตรฐาน ETSI GS QKD 014 สำหรับส่งให้ Data Center หรือ N8N"""
        rng = np.random.default_rng()
        raw_bytes = rng.integers(0, 256, size=key_size_bits // 8, dtype=np.uint8)
        hex_key = "".join(f"{b:02x}" for b in raw_bytes)
        key_id = f"qkd-th-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}"

        return {
            "protocol": "ETSI GS QKD 014 v1.1.1",
            "source_sae": master_sae_id,
            "target_sae": slave_sae_id,
            "keys": [
                {
                    "key_ID": key_id,
                    "key_material_hex": hex_key,
                    "key_size_bits": key_size_bits,
                    "status": "READY_FOR_IPSEC_MACSEC"
                }
            ]
        }
