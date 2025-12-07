import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go

# --- 1. TEORÍA MATEMÁTICA (CINEMÁTICA INVERSA) ---

def get_rotation_matrix(rx, ry, rz):
    # Convierte ángulos de Euler a Matriz de Rotación (Orden ZYX)
    rx, ry, rz = np.radians(rx), np.radians(ry), np.radians(rz)
    
    Rx = np.array([[1, 0, 0], [0, np.cos(rx), -np.sin(rx)], [0, np.sin(rx), np.cos(rx)]])
    Ry = np.array([[np.cos(ry), 0, np.sin(ry)], [0, 1, 0], [-np.sin(ry), 0, np.cos(ry)]])
    Rz = np.array([[np.cos(rz), -np.sin(rz), 0], [np.sin(rz), np.cos(rz), 0], [0, 0, 1]])
    
    return Rz @ Ry @ Rx

def calculate_strut_lengths(rx, ry, rz, tx, ty, tz, COR, base_points, p_local_centered, altura_inicial):
    """Calcula las longitudes de las 6 barras para una corrección específica."""
    
    # Centro inicial del anillo móvil
    center_movil_initial = np.array([0, 0, altura_inicial]) 
    
    # Aplicar Transformación
    R = get_rotation_matrix(rx, ry, rz)
    T_total = np.array([tx, ty, tz]) # Traslación en X, Y, Z

    strut_lengths = []

    for i in range(6):
        # Posición inicial del punto de anclaje i en el sistema global
        p_initial_global = p_local_centered[i] + center_movil_initial

        # 1. Rotar alrededor del COR: R * (p_initial - COR) + COR
        p_rotated_around_cor = (R @ (p_initial_global - COR)) + COR
        
        # 2. Aplicar la Traslación total (incluyendo el alargamiento/compresión)
        p_final_global = p_rotated_around_cor + T_total

        # Calcular longitud de la barra (Distancia Euclidiana)
        dist = np.linalg.norm(p_final_global - base_points[i])
        strut_lengths.append(dist)
        
    return np.array(strut_lengths)

st.set_page_config(layout="wide")
st.title("🛠️ Hexapod Fixator Planner")
st.markdown("Paso 3: Planificación Temporal y Régimen Diario de Corrección.")

# --- 2. CONTROLES (SIDEBAR) ---
st.sidebar.header("1. Geometría del Fijador")
radio_base = st.sidebar.slider("Radio del Anillo Base (mm)", 100, 300, 180)
radio_plataforma = st.sidebar.slider("Radio del Anillo Móvil (mm)", 100, 300, 150)
altura_inicial = st.sidebar.slider("Altura Inicial Anillos (mm)", 100, 400, 200)

st.sidebar.header("2. Deformidad y COR")
st.sidebar.subheader("Centro de Rotación (COR)")
cor_x = st.sidebar.number_input("COR X (mm)", -100.0, 100.0, 0.0, step=5.0)
cor_y = st.sidebar.number_input("COR Y (mm)", -100.0, 100.0, 0.0, step=5.0)
cor_z = st.sidebar.number_input("COR Z (mm)", -100.0, 500.0, 350.0, help="Distancia vertical del COR al anillo base (Z=0)")

st.sidebar.subheader("Corrección Total Deseada")
tz_total = st.sidebar.number_input("Alargamiento Z Total (mm)", -50.0, 100.0, 20.0, help="Traslación total en Z (Alargamiento/Compresión)")
tx_total = st.sidebar.number_input("Traslación X Total (mm)", -50.0, 50.0, 0.0)
ty_total = st.sidebar.number_input("Traslación Y Total (mm)", -50.0, 50.0, 0.0)

rx_total = st.sidebar.slider("Rotación X Total (Pitch)", -30.0, 30.0, 10.0)
ry_total = st.sidebar.slider("Rotación Y Total (Roll)", -30.0, 30.0, 5.0)
rz_total = st.sidebar.slider("Rotación Z Total (Yaw)", -30.0, 30.0, 0.0)

st.sidebar.header("3. Planificación Temporal")
dias_totales = st.sidebar.number_input("Días Totales de Corrección", 1, 365, 30)

# --- 3. CÁLCULOS PREVIOS ---

# Definición de COR
COR = np.array([cor_x, cor_y, cor_z]) 

# Definición de Puntos (Geometría del Paso 1)
base_angles = np.radians([0, 60, 120, 180, 240, 300]) 
platform_angles = np.radians([30, 90, 150, 210, 270, 330]) 

# Puntos Base (Anillo Proximal - Fijo en Z=0)
base_x = radio_base * np.cos(base_angles)
base_y = radio_base * np.sin(base_angles)
base_points = np.vstack((base_x, base_y, np.zeros(6))).T

# Coordenadas relativas de los puntos de anclaje de la plataforma (respecto a su centro 0,0,0)
movil_x = radio_plataforma * np.cos(platform_angles)
movil_y = radio_plataforma * np.sin(platform_angles)
p_local_centered = np.vstack((movil_x, movil_y, np.zeros(6))).T

# Longitudes iniciales (día 0)
longitud_dia0 = calculate_strut_lengths(0, 0, 0, 0, 0, 0, COR, base_points, p_local_centered, altura_inicial)

# --- 4. GENERACIÓN DEL PLAN DIARIO ---

st.header("4. Régimen de Corrección Diario")

if dias_totales > 0:
    # 4.1. Calcular incrementos diarios
    rx_diario = rx_total / dias_totales
    ry_diario = ry_total / dias_totales
    rz_diario = rz_total / dias_totales
    tx_diario = tx_total / dias_totales
    ty_diario = ty_total / dias_totales
    tz_diario = tz_total / dias_totales

    plan_data = []

    # 4.2. Iterar día a día
    for day in range(1, dias_totales + 1):
        # Corrección acumulada al final de este día
        rx_cum = rx_diario * day
        ry_cum = ry_diario * day
        rz_cum = rz_diario * day
        tx_cum = tx_diario * day
        ty_cum = ty_diario * day
        tz_cum = tz_diario * day
        
        # Calcular las longitudes de las barras para la corrección acumulada
        longitudes_finales = calculate_strut_lengths(
            rx_cum, ry_cum, rz_cum, tx_cum, ty_cum, tz_cum, 
            COR, base_points, p_local_centered, altura_inicial
        )
        
        # Calcular el "giro" diario: Longitud de hoy - Longitud de ayer
        if day == 1:
            longitudes_anteriores = longitud_dia0
        else:
            # Usar la longitud del día anterior de la tabla plan_data
            longitudes_anteriores = plan_data[-1][1:] 

        row = [day]
        row.extend([round(l, 2) for l in longitudes_finales])
        plan_data.append(row)

    # 4.3. Crear y mostrar el DataFrame del plan
    columns = ["Día"] + [f"Strut {i+1} (mm)" for i in range(6)]
    df_plan = pd.DataFrame(plan_data, columns=columns)
    
    st.dataframe(df_plan, use_container_width=True)

    # 4.4. Mostrar la última corrección y simulación
    st.subheader("Simulación al Final del Tratamiento (Día {})".format(dias_totales))
    
    # Calcular las longitudes y puntos finales para la visualización 3D final
    R_final = get_rotation_matrix(rx_total, ry_total, rz_total)
    T_final = np.array([tx_total, ty_total, tz_total])
    center_movil_initial = np.array([0, 0, altura_inicial]) 

    movil_points_final = []
    
    for i in range(6):
        p_initial_global = p_local_centered[i] + center_movil_initial
        p_rotated_around_cor = (R_final @ (p_initial_global - COR)) + COR
        p_final_global = p_rotated_around_cor + T_final
        movil_points_final.append(p_final_global)
        
    movil_points_final = np.array(movil_points_final)

else:
    st.warning("Por favor, introduce un número de Días Totales de Corrección mayor a cero.")


# --- 5. VISUALIZACIÓN 3D (Siempre Muestra el Resultado Final) ---

if dias_totales > 0:
    col1, col2 = st.columns([1, 1])

    with col1:
        st.subheader("Longitudes Iniciales (Día 0)")
        df_dia0 = pd.DataFrame({
            "Barra": [f"Strut {i+1}" for i in range(6)],
            "Longitud Inicial (mm)": [round(l, 2) for l in longitud_dia0]
        })
        st.table(df_dia0)
        
        # Mostrar el cambio total para referencia
        longitud_final_struts = calculate_strut_lengths(rx_total, ry_total, rz_total, tx_total, ty_total, tz_total, COR, base_points, p_local_centered, altura_inicial)
        cambio_total = longitud_final_struts - longitud_dia0
        df_cambio = pd.DataFrame({
            "Barra": [f"Strut {i+1}" for i in range(6)],
            "Cambio Total (mm)": [round(c, 2) for c in cambio_total]
        })
        st.subheader("Resumen del Cambio Total")
        st.table(df_cambio)


    with col2:
        st.subheader("Visualización 3D de la Corrección Final")
        fig = go.Figure()

        # Dibujar Anillo Base
        x_base, y_base, z_base = base_points[:,0], base_points[:,1], base_points[:,2]
        fig.add_trace(go.Scatter3d(x=np.append(x_base, x_base[0]), y=np.append(y_base, y_base[0]), z=np.append(z_base, z_base[0]), mode='lines+markers', name='Anillo Base (Fijo)'))

        # Dibujar Anillo Móvil (Final)
        x_movil, y_movil, z_movil = movil_points_final[:,0], movil_points_final[:,1], movil_points_final[:,2]
        fig.add_trace(go.Scatter3d(x=np.append(x_movil, x_movil[0]), y=np.append(y_movil, y_movil[0]), z=np.append(z_movil, z_movil[0]), mode='lines+markers', name='Anillo Móvil (Final)'))

        # Dibujar las 6 Barras (Struts)
        for i in range(6):
            fig.add_trace(go.Scatter3d(
                x=[base_points[i,0], movil_points_final[i,0]],
                y=[base_points[i,1], movil_points_final[i,1]],
                z=[base_points[i,2], movil_points_final[i,2]],
                mode='lines', line=dict(color='grey', width=5), showlegend=False
            ))

        # Dibujar el Centro de Rotación (COR)
        fig.add_trace(go.Scatter3d(
            x=[cor_x], y=[cor_y], z=[cor_z], mode='markers', 
            marker=dict(size=8, color='red'), name='COR'
        ))

        # Configuración de la cámara
        max_range = max(radio_base, radio_plataforma) + 50
        fig.update_layout(scene=dict(
            xaxis=dict(range=[-max_range, max_range], backgroundcolor="rgba(0,0,0,0)"),
            yaxis=dict(range=[-max_range, max_range], backgroundcolor="rgba(0,0,0,0)"),
            zaxis=dict(range=[0, cor_z + 100], backgroundcolor="rgba(0,0,0,0)"),
            aspectmode='manual', aspectratio=dict(x=1, y=1, z=1)
        ), margin=dict(l=0, r=0, b=0, t=0), height=500)

        st.plotly_chart(fig, use_container_width=True)