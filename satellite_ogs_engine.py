import numpy as np
import pandas as pd
from datetime import datetime, timezone


class PhotonicsShieldEngine:
    """
    PhotonicsShield™ Core Engine (Full 7-Lab Suite)
    Space-to-Ground QKD, Fiber Relay, Eavesdropping Detection & Enterprise ROI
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

    # --- LAB 5: Hybrid Space-to-Fiber Relay Simulator ---
    def simulate_space_to_fiber_hybrid(self, sat_key_rate_kbps=50.0, fiber_distance_km=60.0, fiber_loss_db_per_km=0.20, use_trusted_relay=True):
        """จำลองการส่งกุญแจควอนตัมจาก OGS ผ่านสายไฟเบอร์ภาคพื้นดินไปยัง Data Center"""
        total_fiber_loss_db = fiber_distance_km * fiber_loss_db_per_km
        fiber_transmittance = 10 ** (-total_fiber_loss_db / 10.0)
        direct_fiber_rate_kbps = round(sat_key_rate_kbps * fiber_transmittance, 3)

        # หากใช้ Trusted Relay (ETSI QKD KMS Hop-by-Hop) ทุกๆ 40 กม.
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

    # --- LAB 6: Quantum Eavesdropping & Decoy-State Attack Detector ---
    def simulate_eavesdropping_attack(self, intercept_ratio_pct=0.0):
        """จำลองการดักฟังของแฮกเกอร์ (Intercept-Resend / PNS Attack) บนช่องสัญญาณควอนตัม"""
        base_qber = 1.2
        # ตามทฤษฎี BB84 การดักวัดสถานะควอนตัม 100% จะเพิ่ม QBER ขึ้นอีก 25%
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

    # --- LAB 7: Enterprise ROI & HNDL Risk Calculator ---
    def calculate_enterprise_roi(self, breach_cost_million_thb=150.0, hndl_probability_pct=25.0, annual_qkd_subscription_thb=2.4):
        """คำนวณความคุ้มค่าการลงทุน Quantum-Safe Cloud เทียบกับความเสี่ยงข้อมูลรั่วไหล"""
        expected_loss_thb = breach_cost_million_thb * (hndl_probability_pct / 100.0)
        net_risk_reduction_thb = round(expected_loss_thb - annual_qkd_subscription_thb, 2)
        roi_multiple = round(expected_loss_thb / max(annual_qkd_subscription_thb, 0.1), 1)
        return {
            "expected_annual_risk_m_thb": round(expected_loss_thb, 2),
            "annual_service_cost_m_thb": annual_qkd_subscription_thb,
            "net_value_protected_m_thb": net_risk_reduction_thb,
            "roi_multiple": f"{roi_multiple}x"
        }
