"""
FaceSecure - Facial Features Viewer Dashboard
Interactive Streamlit dashboard for viewing and analyzing user facial features
"""

import streamlit as st
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import stats
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database.db_connector import DatabaseConnector
from database.config import Config

# Page configuration
st.set_page_config(
    page_title="FaceSecure - Face Features Viewer",
    page_icon="👤",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
    <style>
    .main {
        padding: 0rem 0rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 20px;
        border-radius: 10px;
        margin: 10px 0;
    }
    </style>
    """, unsafe_allow_html=True)

@st.cache_data
def get_all_users():
    """Get all users from database"""
    query = """
        SELECT id, username, email, quality_score, created_at, last_login
        FROM users
        ORDER BY created_at DESC
    """
    return DatabaseConnector.execute_query(query, fetch=True)

def get_user_face_features(user_id):
    """Get facial features for a specific user"""
    query = """
        SELECT 
            id,
            username,
            email,
            face_template,
            template_hash,
            quality_score,
            created_at,
            last_login
        FROM users
        WHERE id = %s
    """
    return DatabaseConnector.execute_query(query, (user_id,), fetch_one=True)

def plot_single_user_features(features, username):
    """Create 9-subplot visualization for single user"""
    fig = plt.figure(figsize=(16, 12))
    fig.suptitle(f'Facial Features Analysis - User: {username}', fontsize=16, fontweight='bold')
    
    # 1. Feature values line plot
    ax1 = plt.subplot(3, 3, 1)
    ax1.plot(features, linewidth=1.5, color='#667eea')
    ax1.fill_between(range(len(features)), features, alpha=0.3, color='#667eea')
    ax1.set_title('Feature Values Over Dimensions', fontweight='bold')
    ax1.set_xlabel('Feature Index')
    ax1.set_ylabel('Value')
    ax1.grid(True, alpha=0.3)
    
    # 2. Histogram
    ax2 = plt.subplot(3, 3, 2)
    ax2.hist(features, bins=30, color='#764ba2', edgecolor='black', alpha=0.7)
    ax2.set_title('Feature Distribution (Histogram)', fontweight='bold')
    ax2.set_xlabel('Feature Value')
    ax2.set_ylabel('Frequency')
    ax2.grid(True, alpha=0.3, axis='y')
    
    # 3. Box plot
    ax3 = plt.subplot(3, 3, 3)
    bp = ax3.boxplot(features, vert=True, patch_artist=True)
    for patch in bp['boxes']:
        patch.set_facecolor('#667eea')
    ax3.set_title('Feature Value Distribution (Box Plot)', fontweight='bold')
    ax3.set_ylabel('Value')
    ax3.grid(True, alpha=0.3, axis='y')
    
    # 4. Cumulative distribution
    ax4 = plt.subplot(3, 3, 4)
    sorted_features = np.sort(features)
    cumulative = np.arange(1, len(sorted_features) + 1) / len(sorted_features)
    ax4.plot(sorted_features, cumulative, linewidth=2, color='#28a745')
    ax4.set_title('Cumulative Distribution Function', fontweight='bold')
    ax4.set_xlabel('Feature Value')
    ax4.set_ylabel('Cumulative Probability')
    ax4.grid(True, alpha=0.3)
    
    # 5. Pie chart
    ax5 = plt.subplot(3, 3, 5)
    pos_count = np.sum(features > 0)
    neg_count = np.sum(features < 0)
    zero_count = np.sum(features == 0)
    sizes = [pos_count, neg_count, zero_count]
    colors = ['#28a745', '#dc3545', '#6c757d']
    labels = [f'Positive\n({pos_count})', f'Negative\n({neg_count})', f'Zero\n({zero_count})']
    ax5.pie(sizes, labels=labels, colors=colors, autopct='%1.1f%%', startangle=90)
    ax5.set_title('Feature Sign Distribution', fontweight='bold')
    
    # 6. Statistics
    ax6 = plt.subplot(3, 3, 6)
    ax6.axis('off')
    stats_text = f"""STATISTICS
Min:        {np.min(features):.6f}
Max:        {np.max(features):.6f}
Mean:       {np.mean(features):.6f}
Median:     {np.median(features):.6f}
Std Dev:    {np.std(features):.6f}
Variance:   {np.var(features):.6f}
Skewness:   {stats.skew(features):.6f}
Kurtosis:   {stats.kurtosis(features):.6f}"""
    ax6.text(0.1, 0.5, stats_text, fontsize=9, family='monospace',
            verticalalignment='center', bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
    
    # 7. Heatmap
    ax7 = plt.subplot(3, 3, 7)
    features_reshaped = features.reshape(4, 41)
    im = ax7.imshow(features_reshaped, cmap='RdBu_r', aspect='auto')
    ax7.set_title('Feature Heatmap (4x41 Grid)', fontweight='bold')
    ax7.set_xlabel('Feature Index')
    ax7.set_ylabel('Group')
    plt.colorbar(im, ax=ax7)
    
    # 8. Q-Q plot
    ax8 = plt.subplot(3, 3, 8)
    stats.probplot(features, dist="norm", plot=ax8)
    ax8.set_title('Q-Q Plot (Normality Test)', fontweight='bold')
    ax8.grid(True, alpha=0.3)
    
    # 9. Magnitudes
    ax9 = plt.subplot(3, 3, 9)
    magnitudes = np.abs(features)
    ax9.bar(range(len(magnitudes)), magnitudes, color='#ffc107', edgecolor='black', alpha=0.7)
    ax9.set_title('Feature Magnitudes (Absolute Values)', fontweight='bold')
    ax9.set_xlabel('Feature Index')
    ax9.set_ylabel('Magnitude')
    ax9.grid(True, alpha=0.3, axis='y')
    
    plt.tight_layout()
    return fig

def plot_compare_users(features1, features2, username1, username2):
    """Create 9-subplot comparison visualization"""
    euclidean_dist = np.linalg.norm(features1 - features2)
    dot_product = np.dot(features1, features2)
    norm1 = np.linalg.norm(features1)
    norm2 = np.linalg.norm(features2)
    cosine_sim = dot_product / (norm1 * norm2)
    correlation = np.corrcoef(features1, features2)[0, 1]
    mad = np.mean(np.abs(features1 - features2))
    
    fig = plt.figure(figsize=(16, 12))
    fig.suptitle(f'Facial Features Comparison: {username1} vs {username2}', fontsize=16, fontweight='bold')
    
    # 1. Feature values comparison
    ax1 = plt.subplot(3, 3, 1)
    x = np.arange(len(features1))
    width = 0.35
    ax1.bar(x - width/2, features1, width, label=username1, alpha=0.8, color='#667eea')
    ax1.bar(x + width/2, features2, width, label=username2, alpha=0.8, color='#764ba2')
    ax1.set_title('Feature Values Comparison', fontweight='bold')
    ax1.set_xlabel('Feature Index')
    ax1.set_ylabel('Value')
    ax1.legend()
    ax1.grid(True, alpha=0.3, axis='y')
    
    # 2. Feature difference
    ax2 = plt.subplot(3, 3, 2)
    diff = features1 - features2
    colors = ['#28a745' if d >= 0 else '#dc3545' for d in diff]
    ax2.bar(range(len(diff)), diff, color=colors, alpha=0.7, edgecolor='black')
    ax2.axhline(y=0, color='black', linestyle='-', linewidth=0.8)
    ax2.set_title('Feature Difference (User1 - User2)', fontweight='bold')
    ax2.set_xlabel('Feature Index')
    ax2.set_ylabel('Difference')
    ax2.grid(True, alpha=0.3, axis='y')
    
    # 3. Absolute difference
    ax3 = plt.subplot(3, 3, 3)
    abs_diff = np.abs(features1 - features2)
    ax3.plot(abs_diff, linewidth=2, color='#dc3545', marker='o', markersize=3)
    ax3.fill_between(range(len(abs_diff)), abs_diff, alpha=0.3, color='#dc3545')
    ax3.set_title('Absolute Difference', fontweight='bold')
    ax3.set_xlabel('Feature Index')
    ax3.set_ylabel('Absolute Difference')
    ax3.grid(True, alpha=0.3)
    
    # 4. Scatter plot
    ax4 = plt.subplot(3, 3, 4)
    ax4.scatter(features1, features2, alpha=0.6, s=50, color='#667eea', edgecolor='black')
    min_val = min(np.min(features1), np.min(features2))
    max_val = max(np.max(features1), np.max(features2))
    ax4.plot([min_val, max_val], [min_val, max_val], 'r--', linewidth=2, label='Perfect Match')
    ax4.set_title('Feature Scatter Plot', fontweight='bold')
    ax4.set_xlabel(f'{username1} Features')
    ax4.set_ylabel(f'{username2} Features')
    ax4.legend()
    ax4.grid(True, alpha=0.3)
    
    # 5. Metrics
    ax5 = plt.subplot(3, 3, 5)
    ax5.axis('off')
    metrics_text = f"""COMPARISON METRICS
Euclidean Distance:  {euclidean_dist:.6f}
Cosine Similarity:   {cosine_sim:.6f}
Correlation:         {correlation:.6f}
Mean Abs Diff:       {mad:.6f}

INTERPRETATION
Same Person if:
• Euclidean < 0.6
• Cosine > 0.85
• Correlation > 0.80
• MAD < 0.20"""
    ax5.text(0.05, 0.5, metrics_text, fontsize=9, family='monospace',
            verticalalignment='center', bbox=dict(boxstyle='round', facecolor='lightblue', alpha=0.7))
    
    # 6. Distribution comparison
    ax6 = plt.subplot(3, 3, 6)
    ax6.hist(features1, bins=20, alpha=0.6, label=username1, color='#667eea', edgecolor='black')
    ax6.hist(features2, bins=20, alpha=0.6, label=username2, color='#764ba2', edgecolor='black')
    ax6.set_title('Feature Distribution Comparison', fontweight='bold')
    ax6.set_xlabel('Feature Value')
    ax6.set_ylabel('Frequency')
    ax6.legend()
    ax6.grid(True, alpha=0.3, axis='y')
    
    # 7. Cumulative comparison
    ax7 = plt.subplot(3, 3, 7)
    sorted1 = np.sort(features1)
    sorted2 = np.sort(features2)
    cum1 = np.arange(1, len(sorted1) + 1) / len(sorted1)
    cum2 = np.arange(1, len(sorted2) + 1) / len(sorted2)
    ax7.plot(sorted1, cum1, linewidth=2, label=username1, color='#667eea')
    ax7.plot(sorted2, cum2, linewidth=2, label=username2, color='#764ba2')
    ax7.set_title('Cumulative Distribution Comparison', fontweight='bold')
    ax7.set_xlabel('Feature Value')
    ax7.set_ylabel('Cumulative Probability')
    ax7.legend()
    ax7.grid(True, alpha=0.3)
    
    # 8. Metrics bar chart
    ax8 = plt.subplot(3, 3, 8)
    metrics = ['Euclidean\n(lower)', 'Cosine\n(higher)', 'Correlation\n(higher)', 'MAD\n(lower)']
    normalized = [euclidean_dist/1.0, cosine_sim, correlation, mad/0.5]
    colors_bar = ['#dc3545' if v > 0.6 else '#28a745' for v in normalized]
    ax8.bar(metrics, normalized, color=colors_bar, alpha=0.7, edgecolor='black')
    ax8.set_title('Similarity Metrics (Normalized)', fontweight='bold')
    ax8.set_ylabel('Score')
    ax8.grid(True, alpha=0.3, axis='y')
    
    # 9. Statistics comparison
    ax9 = plt.subplot(3, 3, 9)
    ax9.axis('off')
    stats_text = f"""STATISTICS COMPARISON
{username1:20} {username2:20}
Min:  {np.min(features1):8.4f}    {np.min(features2):8.4f}
Max:  {np.max(features1):8.4f}    {np.max(features2):8.4f}
Mean: {np.mean(features1):8.4f}    {np.mean(features2):8.4f}
Std:  {np.std(features1):8.4f}    {np.std(features2):8.4f}"""
    ax9.text(0.05, 0.5, stats_text, fontsize=8, family='monospace',
            verticalalignment='center', bbox=dict(boxstyle='round', facecolor='lightyellow', alpha=0.7))
    
    plt.tight_layout()
    return fig, euclidean_dist, cosine_sim, correlation, mad

# Main app
def main():
    st.title("👤 FaceSecure - Facial Features Viewer")
    st.markdown("Interactive dashboard for analyzing user facial features")
    
    # Sidebar navigation
    page = st.sidebar.radio("Navigation", ["👥 Users", "🔍 Single User", "⚖️ Compare Users"])
    
    if page == "👥 Users":
        st.header("All Users")
        
        users = get_all_users()
        if users:
            # Convert to DataFrame for better display
            df_data = []
            for user in users:
                df_data.append({
                    'ID': user['id'],
                    'Username': user['username'],
                    'Email': user['email'],
                    'Quality': user['quality_score'],
                    'Created': user['created_at'].strftime('%Y-%m-%d %H:%M:%S') if user['created_at'] else 'N/A',
                    'Last Login': user['last_login'].strftime('%Y-%m-%d %H:%M:%S') if user['last_login'] else 'Never'
                })
            
            df = pd.DataFrame(df_data)
            st.dataframe(df, use_container_width=True)
        else:
            st.warning("No users found in database")
    
    elif page == "🔍 Single User":
        st.header("Single User Analysis")
        
        users = get_all_users()
        if users:
            user_options = {f"{u['username']} (ID: {u['id']})": u['id'] for u in users}
            selected_user = st.selectbox("Select User", list(user_options.keys()))
            user_id = user_options[selected_user]
            
            user = get_user_face_features(user_id)
            if user:
                # User info
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Username", user['username'])
                with col2:
                    st.metric("Quality Score", user['quality_score'])
                with col3:
                    st.metric("Created", user['created_at'].strftime('%Y-%m-%d'))
                with col4:
                    st.metric("Last Login", user['last_login'].strftime('%Y-%m-%d') if user['last_login'] else 'Never')
                
                st.markdown("---")
                
                # Feature statistics
                features = np.frombuffer(user['face_template'], dtype=np.float32)
                
                col1, col2, col3, col4, col5 = st.columns(5)
                with col1:
                    st.metric("Min", f"{np.min(features):.4f}")
                with col2:
                    st.metric("Max", f"{np.max(features):.4f}")
                with col3:
                    st.metric("Mean", f"{np.mean(features):.4f}")
                with col4:
                    st.metric("Std Dev", f"{np.std(features):.4f}")
                with col5:
                    st.metric("Median", f"{np.median(features):.4f}")
                
                st.markdown("---")
                
                # Visualizations
                st.subheader("Feature Visualizations")
                fig = plot_single_user_features(features, user['username'])
                st.pyplot(fig)
                
                # Feature values table
                st.subheader("Feature Values (First 20)")
                feature_df = pd.DataFrame({
                    'Index': range(min(20, len(features))),
                    'Value': features[:20]
                })
                st.dataframe(feature_df, use_container_width=True)
        else:
            st.warning("No users found in database")
    
    elif page == "⚖️ Compare Users":
        st.header("Compare Two Users")
        
        users = get_all_users()
        if users and len(users) >= 2:
            col1, col2 = st.columns(2)
            
            user_options = {f"{u['username']} (ID: {u['id']})": u['id'] for u in users}
            
            with col1:
                selected_user1 = st.selectbox("Select First User", list(user_options.keys()))
                user_id1 = user_options[selected_user1]
            
            with col2:
                selected_user2 = st.selectbox("Select Second User", list(user_options.keys()), index=1)
                user_id2 = user_options[selected_user2]
            
            if user_id1 != user_id2:
                user1 = get_user_face_features(user_id1)
                user2 = get_user_face_features(user_id2)
                
                if user1 and user2:
                    features1 = np.frombuffer(user1['face_template'], dtype=np.float32)
                    features2 = np.frombuffer(user2['face_template'], dtype=np.float32)
                    
                    # Calculate metrics
                    fig, euclidean_dist, cosine_sim, correlation, mad = plot_compare_users(
                        features1, features2, user1['username'], user2['username']
                    )
                    
                    # Display metrics
                    st.markdown("---")
                    col1, col2, col3, col4 = st.columns(4)
                    
                    with col1:
                        st.metric("Euclidean Distance", f"{euclidean_dist:.6f}", 
                                 delta="Lower is better" if euclidean_dist < 0.6 else "Different people")
                    
                    with col2:
                        st.metric("Cosine Similarity", f"{cosine_sim:.6f}",
                                 delta="Higher is better" if cosine_sim > 0.85 else "Different people")
                    
                    with col3:
                        st.metric("Correlation", f"{correlation:.6f}",
                                 delta="Higher is better" if correlation > 0.80 else "Different people")
                    
                    with col4:
                        st.metric("Mean Abs Diff", f"{mad:.6f}",
                                 delta="Lower is better" if mad < 0.20 else "Different people")
                    
                    st.markdown("---")
                    
                    # Interpretation
                    st.subheader("Interpretation")
                    same_person = (euclidean_dist < 0.6 and cosine_sim > 0.85 and 
                                  correlation > 0.80 and mad < 0.20)
                    
                    if same_person:
                        st.success("✅ **SAME PERSON** - Features match!")
                    else:
                        st.error("❌ **DIFFERENT PEOPLE** - Features don't match")
                    
                    st.markdown("---")
                    
                    # Visualizations
                    st.subheader("Comparison Visualizations")
                    st.pyplot(fig)
            else:
                st.warning("Please select two different users")
        else:
            st.warning("Need at least 2 users to compare")

if __name__ == "__main__":
    main()
