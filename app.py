import streamlit as st
import pandas as pd
import numpy as np
import io

# Set up the UI layout
st.set_page_config(page_title="Universal ECU Base Map Generator", layout="wide")
st.title("🌐 Universal ECU Base Map Generator")
st.markdown("Build a theoretical baseline for any project car to get it running and driving safely.")

# --- SESSION STATE INITIALIZATION ---
if 've_map' not in st.session_state:
    st.session_state.ve_map = None
if 'snapshot' not in st.session_state:
    st.session_state.snapshot = None

# --- SIDEBAR: ENGINE & FUEL CONSTANTS ---
st.sidebar.header("🏎️ Engine & Fuel Setup")
engine_model = st.sidebar.text_input("Engine Model", value="Toyota 3S-GE Blacktop")
cylinders = st.sidebar.number_input("Cylinders", value=4, step=1)
disp = st.sidebar.number_input("Total Displacement (cc)", value=1998)
inj_size = st.sidebar.number_input("Injector Size (cc/min)", value=340)

st.sidebar.markdown("---")
st.sidebar.header("⛽ Fuel Targets")
lambda_target = st.sidebar.number_input("Target Lambda", value=0.92, step=0.01)
stoic_afr = st.sidebar.number_input("Stoichiometric AFR", value=14.7)
injection_mode = st.sidebar.selectbox("Injection Mode", ["Sequential (1 squirt/720°)", "Batch/Group (2 squirts/720°)"])
ijpu = st.sidebar.number_input("Master IJPU (ms)", value=15.0, step=0.1, help="This scales the % of Master table below.")

# --- SIDEBAR: INTAKE CONFIGURATION ---
st.sidebar.markdown("---")
st.sidebar.header("🌪️ Intake Configuration")
intake_type = st.sidebar.selectbox(
    "Intake Setup",
    ["Stock / Restrictive", "Performance Manifold / Large TB", "Short Runner / Race Ported", "Individual Throttle Bodies (ITBs)"]
)

# --- SIDEBAR: LOCAL ENVIRONMENT ---
st.sidebar.markdown("---")
st.sidebar.header("🌍 Environment")
temp_c = st.sidebar.number_input("Air Temp (°C)", value=15.0)
altitude_m = st.sidebar.number_input("Altitude (m)", value=200.0) 
baro_hpa = st.sidebar.number_input("Sea Level Baro (hPa)", value=1013.25)

# Physics: Air Density
p0 = baro_hpa * 100.0
pressure_pa = p0 * ((1 - (2.25577e-5 * altitude_m)) ** 5.25588)
temp_k = temp_c + 273.15
density_kg_m3 = pressure_pa / (287.058 * temp_k)
air_density = density_kg_m3 / 1000.0
st.sidebar.info(f"Air Density: **{air_density:.6f} g/cc**")

# --- SIDEBAR: RESOLUTION ---
st.sidebar.markdown("---")
st.sidebar.header("📏 Table Resolution")
rpm_max = st.sidebar.number_input("Max RPM", value=9000, step=500)
rpm_step = st.sidebar.number_input("RPM Step", value=500, step=100)
map_step = st.sidebar.number_input("MAP Step (kPa)", value=10, step=5)

rpm_bins = list(range(0, int(rpm_max) + int(rpm_step), int(rpm_step)))
map_bins = list(range(100, -1, -int(map_step)))

# --- AI PROMPT GENERATOR ---
st.markdown("---")
st.subheader("🤖 AI VE Prompt Generator")
flow_context = {
    "Stock / Restrictive": "The engine has a stock, restrictive intake manifold. VE should peak around 82-85% in the mid-range and taper off significantly to 70-75% at high RPM due to intake choking.",
    "Performance Manifold / Large TB": "The engine has an upgraded manifold and throttle body. VE should be strong, peaking around 90-92% and maintaining better flow into high RPM.",
    "Short Runner / Race Ported": "High-flow setup designed for high RPM. VE will be lower at low RPM due to poor port velocity but should peak around 95-98% at high RPM.",
    "Individual Throttle Bodies (ITBs)": "Maximum atmospheric filling. VE should be very high (98-102%) at torque peak with excellent response across the board."
}

ai_prompt = f"""Act as an expert motorsport engine tuner. I am building a base map for a {engine_model} ({int(disp)}cc, {cylinders} cylinders).
Intake Setup: {intake_type}
Flow Constraint: {flow_context[intake_type]}
Please generate a highly accurate Volumetric Efficiency (VE) table. 
- Displacement: {int(disp)} cc | Injectors: {int(inj_size)} cc/min | Target Lambda: {lambda_target}
- {len(rpm_bins)} RPM columns (X-Axis): {', '.join(map(str, rpm_bins))}
- {len(map_bins)} MAP rows (Y-Axis): {', '.join(map(str, map_bins))}
FORMATTING: Output ONLY raw decimal CSV values. Exactly {len(rpm_bins)} numbers per line across {len(map_bins)} lines."""
st.code(ai_prompt, language="text")

# --- DATA PERSISTENCE & UNDO ---
st.markdown("---")
st.subheader("📥 Data Management")
col_p, col_u = st.columns([3, 1])
with col_p:
    pasted_data = st.text_area("Paste AI CSV Data here:", height=68)
with col_u:
    st.write("###")
    if st.button("💾 Save Snapshot"):
        st.session_state.snapshot = st.session_state.ve_map.copy()
        st.toast("Snapshot Saved!")
    if st.button("⏪ Restore Undo Point"):
        if st.session_state.snapshot is not None:
            st.session_state.ve_map = st.session_state.snapshot.copy()
            st.rerun()

# --- DEFAULT VE MAP (3S-GE) ---
default_ve_data = [
    [0.50, 0.60, 0.65, 0.70, 0.75, 0.78, 0.82, 0.85, 0.88, 0.90, 0.92, 0.95, 0.98, 0.98, 0.96, 0.94, 0.92, 0.91, 0.90],
    [0.50, 0.58, 0.63, 0.68, 0.73, 0.76, 0.80, 0.83, 0.86, 0.88, 0.90, 0.93, 0.96, 0.96, 0.94, 0.92, 0.90, 0.89, 0.88],
    [0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.82, 0.85, 0.88, 0.90, 0.92, 0.94, 0.94, 0.92, 0.90, 0.88, 0.86, 0.85],
    [0.48, 0.53, 0.58, 0.63, 0.68, 0.72, 0.78, 0.80, 0.82, 0.85, 0.88, 0.90, 0.92, 0.91, 0.90, 0.88, 0.85, 0.83, 0.81],
    [0.45, 0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.78, 0.80, 0.83, 0.85, 0.87, 0.88, 0.87, 0.85, 0.83, 0.80, 0.78, 0.75],
    [0.42, 0.48, 0.52, 0.58, 0.62, 0.68, 0.72, 0.75, 0.78, 0.80, 0.82, 0.84, 0.85, 0.84, 0.82, 0.80, 0.78, 0.75, 0.72],
    [0.40, 0.45, 0.50, 0.55, 0.60, 0.65, 0.70, 0.72, 0.75, 0.78, 0.80, 0.81, 0.82, 0.81, 0.80, 0.78, 0.75, 0.72, 0.70],
    [0.38, 0.42, 0.48, 0.52, 0.55, 0.60, 0.62, 0.65, 0.68, 0.70, 0.72, 0.74, 0.75, 0.74, 0.72, 0.70, 0.68, 0.65, 0.62],
    [0.35, 0.40, 0.45, 0.48, 0.50, 0.52, 0.55, 0.58, 0.60, 0.62, 0.65, 0.65, 0.65, 0.64, 0.60, 0.58, 0.55, 0.52, 0.50],
    [0.20, 0.25, 0.30, 0.35, 0.38, 0.40, 0.42, 0.45, 0.48, 0.50, 0.52, 0.52, 0.52, 0.50, 0.48, 0.45, 0.42, 0.40, 0.38],
    [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00]
]

# Initialization
if st.session_state.ve_map is None or st.session_state.ve_map.shape != (len(map_bins), len(rpm_bins)):
    if rpm_max == 9000 and rpm_step == 500:
        st.session_state.ve_map = pd.DataFrame(default_ve_data, index=map_bins, columns=rpm_bins)
    else:
        st.session_state.ve_map = pd.DataFrame(np.full((len(map_bins), len(rpm_bins)), 0.65), index=map_bins, columns=rpm_bins)

if pasted_data:
    try:
        clean_p = pasted_data.replace('```csv', '').replace('```', '').strip()
        p_df = pd.read_csv(io.StringIO(clean_p), header=None)
        if p_df.shape == (len(map_bins), len(rpm_bins)):
            n_m = p_df.to_numpy()
            if n_m.max() > 1.5: n_m = n_m / 100.0
            st.session_state.ve_map = pd.DataFrame(n_m, index=map_bins, columns=rpm_bins)
            st.success("✅ Map Imported!")
    except: st.error("❌ Data error.")

# --- INTERACTIVE GHOST TABLE ---
st.markdown("---")
st.subheader("1. Interactive VE Table")
st.info("💡 **Ctrl + Z** works here!")
edited_ve_df = st.data_editor(st.session_state.ve_map, use_container_width=True, key="ve_editor")
st.session_state.ve_map = edited_ve_df 

# --- CALCULATIONS ---
pw_df = pd.DataFrame(index=map_bins, columns=rpm_bins)
master_df = pd.DataFrame(index=map_bins, columns=rpm_bins)

for row_idx, map_val in enumerate(map_bins):
    for col_idx, rpm_val in enumerate(rpm_bins):
        ve_val = edited_ve_df.iloc[row_idx, col_idx]
        f_mass = ((disp/cylinders) * (map_val/101.3) * ve_val * air_density) / (lambda_target * stoic_afr)
        req_pw = (f_mass / 0.74) / (inj_size / 60000)
        
        pw_df.iloc[row_idx, col_idx] = round(req_pw, 3)
        # RECONNECT IJPU SCALE: (Required Pulse / Master Pulse) * 100
        master_df.iloc[row_idx, col_idx] = round((req_pw / ijpu) * 100, 1) if ijpu > 0 else 0.0

# --- OUTPUTS ---
st.markdown("---")
col_pw, col_m = st.columns(2)
with col_pw:
    st.subheader("⏱️ Pulse Width (ms)")
    st.dataframe(pw_df, use_container_width=True)
with col_m:
    st.subheader("📊 % of Master (IJPU)")
    st.dataframe(master_df, use_container_width=True)
    st.markdown(f"*Table values are calculated relative to an IJPU of **{ijpu}ms**.*")

# --- IAT TRIM & LEGAL ---
st.markdown("---")
st.subheader("🌡️ IAT Fuel Trim Table")
iat_range = list(range(-50, 210, 10))
baseline_k = temp_c + 273.15
iat_df = pd.DataFrame({"Temp": iat_range, "Trim %": [round(((baseline_k / (t + 273.15)) - 1) * 100, 1) for t in iat_range]}).set_index("Temp")
st.table(iat_df.T)

st.warning("### ⚠️ LEGAL DISCLAIMER")
st.write("Baseline reference only. The creator is not responsible for engine failure. Finalise tune on a dyno.")