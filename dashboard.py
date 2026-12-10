import streamlit as st
import pandas as pd
import plotly.express as px

# Configuration de la page
st.set_page_config(page_title="Taxi Data Dashboard", layout="wide")
st.title("🚕 Tableau de Bord - Analyse des Taxis (Yellow Cab)")

# --- CHARGEMENT DES DONNÉES ---
@st.cache_data
def load_speed_data():
    # Nettoyage des lignes vides ou tronquées lors de la lecture
    df = pd.read_csv('resultats_vitesse.txt', sep='\t')
    df = df.dropna()
    # Filtrer les aberrations (vitesses théoriques > 100 mph souvent dues à des erreurs de saisie de date/durée)
    df_clean = df[df['Speed_Range'].str.split('-').str[0].astype(int) <= 80]
    return df, df_clean

@st.cache_data
def load_hourly_data():
    return pd.read_csv('course_par_heure.txt', sep='\t')

@st.cache_data
def load_zone_data():
    return pd.read_csv('resultats_revenu_zone.txt', sep='\t')

# Chargement effectif
try:
    df_speed_raw, df_speed = load_speed_data()
    df_hourly = load_hourly_data()
    df_zone = load_zone_data()
except Exception as e:
    st.error(f"Erreur lors du chargement des fichiers. Vérifiez qu'ils sont bien dans le même dossier. Détails : {e}")
    st.stop()


# --- ONGLET 1 : VUE GLOBALE & HORAIRE ---
tab1, tab2, tab3 = st.tabs(["🕒 Activité par Heure", "📍 Analyse des Zones", "⚡ Distribution des Vitesses"])

with tab1:
    st.header("Analyse de l'Activité Horaire")
    
    # Indicateurs clés (KPIs)
    total_trips = df_hourly['Trips'].sum()
    total_rev = df_hourly['Total_Revenue'].sum()
    avg_rev_global = total_rev / total_trips
    
    col1, col2, col3 = st.columns(3)
    col1.metric("Nombre total de courses", f"{total_trips:,}")
    col2.metric("Chiffre d'Affaires Total", f"${total_rev:,.2f}")
    col3.metric("Revenu Moyen / Course", f"${avg_rev_global:.2f}")
    
    st.markdown("---")
    
    # Graphiques horaires
    col_g1, col_g2 = st.columns(2)
    
    with col_g1:
        fig_trips = px.bar(df_hourly, x='Hour', y='Trips', 
                           title="Nombre de courses par heure de la journée",
                           labels={'Hour': 'Heure de la journée', 'Trips': 'Nombre de trajets'},
                           color='Trips', color_continuous_scale='Blues')
        st.plotly_chart(fig_trips, use_container_width=True)
        
    with col_g2:
        fig_rev = px.line(df_hourly, x='Hour', y='Avg_Revenue', 
                          title="Revenu moyen par course selon l'heure",
                          labels={'Hour': 'Heure de la journée', 'Avg_Revenue': 'Revenu Moyen ($)'},
                          markers=True)
        st.plotly_chart(fig_rev, use_container_width=True)


# --- ONGLET 2 : ANALYSE DES ZONES ---
with tab2:
    st.header("Performances Financières par Zone (Pickup)")
    
    # Filtre interactif pour isoler des zones spécifiques
    top_n = st.slider("Afficher le top des zones les plus rentables :", min_value=5, max_value=50, value=15)
    
    # Nettoyage de la colonne pour le taux de pourboire (retrait du %)
    df_zone['Tip_Rate_Num'] = df_zone['Avg_Tip_Rate'].str.rstrip('%').astype('float')
    
    top_zones_rev = df_zone.nlargest(top_n, 'Total_Revenue')
    
    col_z1, col_z2 = st.columns(2)
    
    with col_z1:
        fig_zone_rev = px.bar(top_zones_rev, x='Zone', y='Total_Revenue',
                              title=f"Top {top_n} des zones générant le plus de revenus",
                              labels={'Total_Revenue': 'Revenu global ($)', 'Zone': 'ID de la Zone'},
                              color='Total_Revenue', color_continuous_scale='Viridis')
        # Forcer l'axe X en catégorie pour éviter les échelles numériques continues
        fig_zone_rev.update_layout(xaxis_type='category')
        st.plotly_chart(fig_zone_rev, use_container_width=True)
        
    with col_z2:
        # Top zones par taux de pourboire (filtré sur les zones ayant un minimum de courses pour éviter les extrêmes à 1 course)
        min_trips = st.number_input("Minimum de courses pour l'analyse des pourboires :", value=100)
        df_filtered_tips = df_zone[df_zone['Trips'] >= min_trips]
        top_zones_tips = df_filtered_tips.nlargest(top_n, 'Tip_Rate_Num')
        
        fig_zone_tips = px.bar(top_zones_tips, x='Zone', y='Tip_Rate_Num',
                               title=f"Top {top_n} des zones avec le meilleur taux de pourboire moyen",
                               labels={'Tip_Rate_Num': 'Taux de pourboire moyen (%)', 'Zone': 'ID de la Zone'},
                               color='Tip_Rate_Num', color_continuous_scale='Magma')
        fig_zone_tips.update_layout(xaxis_type='category')
        st.plotly_chart(fig_zone_tips, use_container_width=True)

    # Tableau de données brut triable
    st.subheader("Données brutes des zones")
    st.dataframe(df_zone[['Zone', 'Total_Revenue', 'Trips', 'Avg_Tip_Rate']], use_container_width=True)


# --- ONGLET 3 : DISTRIBUTION DES VITESSES ---
with tab3:
    st.header("Analyse des Vitesses de Déplacement")
    
    st.info("💡 Note : Les trajets indiquant des vitesses supérieures à 80 mph ont été masqués par défaut car ils représentent de probables anomalies de saisie dans le jeu de données.")
    
    show_all = st.checkbox("Afficher les données brutes (incluant les anomalies de vitesse élevée)")
    data_to_plot = df_speed_raw if show_all else df_speed

    fig_speed = px.bar(data_to_plot, x='Speed_Range', y='Trip_Count',
                       title="Répartition des trajets par tranche de vitesse",
                       labels={'Speed_Range': 'Tranche de vitesse (mph)', 'Trip_Count': 'Nombre de courses'},
                       color='Trip_Count', color_continuous_scale='YlOrRd')
    
    st.plotly_chart(fig_speed, use_container_width=True)