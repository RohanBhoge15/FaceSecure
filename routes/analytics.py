"""
Analytics Module
Generates visualizations and statistics for admin dashboard
Uses matplotlib and seaborn for chart generation
"""

import matplotlib
matplotlib.use('Agg')  # Non-interactive backend for server use
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import os
from database.config import Config
from database.db_connector import DatabaseConnector
import logging

logger = logging.getLogger(__name__)

# Set style
sns.set_style("whitegrid")
plt.rcParams['figure.facecolor'] = 'white'
plt.rcParams['axes.facecolor'] = '#f8f9fa'


class Analytics:
    """Generate analytics and visualizations"""
    
    def __init__(self):
        self.config = Config
        self.analytics_config = Config.ANALYTICS
        self.chart_folder = self.analytics_config['chart_folder']
        
        # Ensure chart folder exists
        os.makedirs(self.chart_folder, exist_ok=True)
    
    def get_system_statistics(self):
        """
        Get comprehensive system statistics
        
        Returns:
            dict with all statistics
        """
        try:
            stats = {}
            
            # User statistics
            user_stats = self._get_user_statistics()
            stats.update(user_stats)
            
            # Authentication statistics
            auth_stats = self._get_authentication_statistics()
            stats.update(auth_stats)
            
            # File statistics
            file_stats = self._get_file_statistics()
            stats.update(file_stats)
            
            # System health
            health_stats = self._get_system_health()
            stats.update(health_stats)
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting system statistics: {e}")
            return {}
    
    def _get_user_statistics(self):
        """Get user-related statistics"""
        try:
            with DatabaseConnector.get_cursor() as cursor:
                # Total users
                cursor.execute("SELECT COUNT(*) as count FROM users WHERE is_active = 1")
                total_users = cursor.fetchone()['count']
                
                # Users by quality score
                cursor.execute("""
                    SELECT quality_score, COUNT(*) as count
                    FROM users
                    WHERE is_active = 1
                    GROUP BY quality_score
                """)
                quality_distribution = {row['quality_score']: row['count'] for row in cursor.fetchall()}
                
                # New users today
                cursor.execute("""
                    SELECT COUNT(*) as count
                    FROM users
                    WHERE DATE(created_at) = CURDATE()
                """)
                new_users_today = cursor.fetchone()['count']
                
                # Active users (logged in last 7 days)
                cursor.execute("""
                    SELECT COUNT(*) as count
                    FROM users
                    WHERE last_login >= DATE_SUB(NOW(), INTERVAL 7 DAY)
                    AND is_active = 1
                """)
                active_users = cursor.fetchone()['count']
                
                # Locked accounts
                cursor.execute("""
                    SELECT COUNT(*) as count
                    FROM users
                    WHERE is_locked = 1
                """)
                locked_accounts = cursor.fetchone()['count']
                
                return {
                    'total_users': total_users,
                    'quality_distribution': quality_distribution,
                    'new_users_today': new_users_today,
                    'active_users_7d': active_users,
                    'locked_accounts': locked_accounts,
                    'high_quality_users': quality_distribution.get('HIGH', 0),
                    'medium_quality_users': quality_distribution.get('MEDIUM', 0),
                    'low_quality_users': quality_distribution.get('LOW', 0)
                }
                
        except Exception as e:
            logger.error(f"Error getting user statistics: {e}")
            return {}
    
    def _get_authentication_statistics(self):
        """Get authentication-related statistics"""
        try:
            with DatabaseConnector.get_cursor() as cursor:
                # Total login attempts
                cursor.execute("SELECT COUNT(*) as count FROM login_attempts")
                total_attempts = cursor.fetchone()['count']
                
                # Successful logins
                cursor.execute("SELECT COUNT(*) as count FROM login_attempts WHERE success = 1")
                successful_logins = cursor.fetchone()['count']
                
                # Failed logins
                failed_logins = total_attempts - successful_logins
                
                # Success rate
                success_rate = (successful_logins / total_attempts * 100) if total_attempts > 0 else 0
                
                # Today's statistics
                cursor.execute("""
                    SELECT 
                        COUNT(*) as total,
                        SUM(success) as successful
                    FROM login_attempts
                    WHERE DATE(attempt_time) = CURDATE()
                """)
                today = cursor.fetchone()
                today_total = today['total'] if today else 0
                today_successful = today['successful'] if today and today['successful'] else 0
                today_success_rate = (today_successful / today_total * 100) if today_total > 0 else 0
                
                # Average confidence score
                cursor.execute("""
                    SELECT AVG(confidence_score) as avg_confidence
                    FROM login_attempts
                    WHERE success = 1 AND confidence_score IS NOT NULL
                """)
                result = cursor.fetchone()
                avg_confidence = float(result['avg_confidence']) if result and result['avg_confidence'] else 0
                
                # Recent failed attempts (last 24 hours)
                cursor.execute("""
                    SELECT COUNT(*) as count
                    FROM login_attempts
                    WHERE success = 0 
                    AND attempt_time >= DATE_SUB(NOW(), INTERVAL 24 HOUR)
                """)
                recent_failures = cursor.fetchone()['count']
                
                return {
                    'total_login_attempts': total_attempts,
                    'successful_logins': successful_logins,
                    'failed_logins': failed_logins,
                    'success_rate': round(success_rate, 2),
                    'today_logins': today_total,
                    'today_successful': today_successful,
                    'today_success_rate': round(today_success_rate, 2),
                    'avg_confidence_score': round(avg_confidence, 2),
                    'recent_failures_24h': recent_failures
                }
                
        except Exception as e:
            logger.error(f"Error getting authentication statistics: {e}")
            return {}
    
    def _get_file_statistics(self):
        """Get file-related statistics"""
        try:
            with DatabaseConnector.get_cursor() as cursor:
                # Total files
                cursor.execute("SELECT COUNT(*) as count FROM files")
                total_files = cursor.fetchone()['count']
                
                # Files by type
                cursor.execute("""
                    SELECT file_type, COUNT(*) as count
                    FROM files
                    GROUP BY file_type
                """)
                files_by_type = {row['file_type']: row['count'] for row in cursor.fetchall()}
                
                # Total storage used
                cursor.execute("SELECT SUM(file_size) as total_size FROM files")
                result = cursor.fetchone()
                total_storage = result['total_size'] if result and result['total_size'] else 0
                total_storage_mb = round(total_storage / (1024 * 1024), 2)
                
                # Locked vs unlocked files
                cursor.execute("""
                    SELECT is_locked, COUNT(*) as count
                    FROM files
                    GROUP BY is_locked
                """)
                lock_status = {('locked' if row['is_locked'] else 'unlocked'): row['count'] 
                              for row in cursor.fetchall()}
                
                # Files uploaded today
                cursor.execute("""
                    SELECT COUNT(*) as count
                    FROM files
                    WHERE DATE(uploaded_at) = CURDATE()
                """)
                files_today = cursor.fetchone()['count']
                
                # Total file accesses
                cursor.execute("SELECT COUNT(*) as count FROM file_access_logs")
                total_accesses = cursor.fetchone()['count']
                
                # Access actions breakdown
                cursor.execute("""
                    SELECT action, COUNT(*) as count
                    FROM file_access_logs
                    GROUP BY action
                """)
                access_actions = {row['action']: row['count'] for row in cursor.fetchall()}
                
                return {
                    'total_files': total_files,
                    'files_by_type': files_by_type,
                    'total_storage_bytes': total_storage,
                    'total_storage_mb': total_storage_mb,
                    'locked_files': lock_status.get('locked', 0),
                    'unlocked_files': lock_status.get('unlocked', 0),
                    'files_uploaded_today': files_today,
                    'total_file_accesses': total_accesses,
                    'access_actions': access_actions
                }
                
        except Exception as e:
            logger.error(f"Error getting file statistics: {e}")
            return {}
    
    def _get_system_health(self):
        """Get system health metrics"""
        try:
            import psutil
            
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            
            # Memory usage
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            memory_used_mb = round(memory.used / (1024 * 1024), 2)
            memory_total_mb = round(memory.total / (1024 * 1024), 2)
            
            # Disk usage
            disk = psutil.disk_usage(self.config.BASE_DIR)
            disk_percent = disk.percent
            disk_used_gb = round(disk.used / (1024 ** 3), 2)
            disk_total_gb = round(disk.total / (1024 ** 3), 2)
            
            # Database status
            db_stats = DatabaseConnector.get_database_stats()
            
            return {
                'cpu_usage_percent': cpu_percent,
                'memory_usage_percent': memory_percent,
                'memory_used_mb': memory_used_mb,
                'memory_total_mb': memory_total_mb,
                'disk_usage_percent': disk_percent,
                'disk_used_gb': disk_used_gb,
                'disk_total_gb': disk_total_gb,
                'database_connected': db_stats['connected'],
                'database_size': db_stats['database_size']
            }
            
        except Exception as e:
            logger.error(f"Error getting system health: {e}")
            return {}
    
    def generate_authentication_chart(self):
        """Generate authentication success rate chart"""
        try:
            with DatabaseConnector.get_cursor() as cursor:
                # Get daily login data for last 30 days
                cursor.execute("""
                    SELECT 
                        DATE(attempt_time) as date,
                        COUNT(*) as total,
                        SUM(success) as successful
                    FROM login_attempts
                    WHERE attempt_time >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
                    GROUP BY DATE(attempt_time)
                    ORDER BY date
                """)
                data = cursor.fetchall()
            
            if not data:
                return None
            
            # Prepare data
            dates = [row['date'] for row in data]
            total = [row['total'] for row in data]
            successful = [row['successful'] if row['successful'] else 0 for row in data]
            success_rate = [(s/t*100 if t > 0 else 0) for s, t in zip(successful, total)]
            
            # Create figure
            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8))
            
            # Plot 1: Attempt counts
            ax1.plot(dates, total, marker='o', label='Total Attempts', color='#007bff', linewidth=2)
            ax1.plot(dates, successful, marker='s', label='Successful', color='#28a745', linewidth=2)
            ax1.fill_between(dates, successful, alpha=0.3, color='#28a745')
            ax1.set_xlabel('Date', fontsize=12)
            ax1.set_ylabel('Number of Attempts', fontsize=12)
            ax1.set_title('Login Attempts Over Time', fontsize=14, fontweight='bold')
            ax1.legend()
            ax1.grid(True, alpha=0.3)
            plt.setp(ax1.xaxis.get_majorticklabels(), rotation=45)
            
            # Plot 2: Success rate
            ax2.plot(dates, success_rate, marker='D', color='#6f42c1', linewidth=2)
            ax2.fill_between(dates, success_rate, alpha=0.3, color='#6f42c1')
            ax2.set_xlabel('Date', fontsize=12)
            ax2.set_ylabel('Success Rate (%)', fontsize=12)
            ax2.set_title('Authentication Success Rate', fontsize=14, fontweight='bold')
            ax2.set_ylim(0, 105)
            ax2.grid(True, alpha=0.3)
            plt.setp(ax2.xaxis.get_majorticklabels(), rotation=45)
            
            plt.tight_layout()
            
            # Save chart
            chart_path = os.path.join(self.chart_folder, 'authentication_chart.png')
            plt.savefig(chart_path, dpi=self.analytics_config['chart_dpi'], bbox_inches='tight')
            plt.close()
            
            logger.info(f"✓ Authentication chart generated: {chart_path}")
            return 'authentication_chart.png'
            
        except Exception as e:
            logger.error(f"Error generating authentication chart: {e}")
            return None
    
    def generate_file_access_chart(self):
        """Generate file access patterns chart"""
        try:
            with DatabaseConnector.get_cursor() as cursor:
                # Get file access data for last 30 days
                cursor.execute("""
                    SELECT 
                        DATE(access_time) as date,
                        action,
                        COUNT(*) as count
                    FROM file_access_logs
                    WHERE access_time >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
                    GROUP BY DATE(access_time), action
                    ORDER BY date, action
                """)
                data = cursor.fetchall()
            
            if not data:
                return None
            
            # Prepare data
            df = pd.DataFrame(data)
            pivot_data = df.pivot_table(index='date', columns='action', values='count', fill_value=0)
            
            # Create figure
            fig, ax = plt.subplots(figsize=(12, 6))
            
            # Stacked area chart
            pivot_data.plot(kind='area', stacked=True, ax=ax, alpha=0.7,
                           color=self.analytics_config['color_palette'])
            
            ax.set_xlabel('Date', fontsize=12)
            ax.set_ylabel('Number of Actions', fontsize=12)
            ax.set_title('File Access Patterns', fontsize=14, fontweight='bold')
            ax.legend(title='Action', loc='upper left')
            ax.grid(True, alpha=0.3)
            plt.setp(ax.xaxis.get_majorticklabels(), rotation=45)
            
            plt.tight_layout()
            
            # Save chart
            chart_path = os.path.join(self.chart_folder, 'file_access_chart.png')
            plt.savefig(chart_path, dpi=self.analytics_config['chart_dpi'], bbox_inches='tight')
            plt.close()
            
            logger.info(f"✓ File access chart generated: {chart_path}")
            return 'file_access_chart.png'
            
        except Exception as e:
            logger.error(f"Error generating file access chart: {e}")
            return None
    
    def generate_user_distribution_chart(self):
        """Generate user distribution charts"""
        try:
            with DatabaseConnector.get_cursor() as cursor:
                # Quality score distribution
                cursor.execute("""
                    SELECT quality_score, COUNT(*) as count
                    FROM users
                    WHERE is_active = 1
                    GROUP BY quality_score
                """)
                quality_data = cursor.fetchall()
                
                # User registration over time
                cursor.execute("""
                    SELECT 
                        DATE_FORMAT(created_at, '%Y-%m') as month,
                        COUNT(*) as count
                    FROM users
                    WHERE created_at >= DATE_SUB(CURDATE(), INTERVAL 12 MONTH)
                    GROUP BY DATE_FORMAT(created_at, '%Y-%m')
                    ORDER BY month
                """)
                registration_data = cursor.fetchall()
            
            if not quality_data and not registration_data:
                return None
            
            # Create figure with subplots
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
            
            # Plot 1: Quality score distribution (pie chart)
            if quality_data:
                labels = [row['quality_score'] for row in quality_data]
                sizes = [row['count'] for row in quality_data]
                colors = {'HIGH': '#28a745', 'MEDIUM': '#ffc107', 'LOW': '#dc3545'}
                plot_colors = [colors.get(label, '#6c757d') for label in labels]
                
                ax1.pie(sizes, labels=labels, autopct='%1.1f%%', startangle=90,
                       colors=plot_colors, textprops={'fontsize': 11})
                ax1.set_title('User Quality Distribution', fontsize=14, fontweight='bold')
            
            # Plot 2: Registration trend (bar chart)
            if registration_data:
                months = [row['month'] for row in registration_data]
                counts = [row['count'] for row in registration_data]
                
                ax2.bar(months, counts, color='#6f42c1', alpha=0.7)
                ax2.set_xlabel('Month', fontsize=12)
                ax2.set_ylabel('New Users', fontsize=12)
                ax2.set_title('User Registration Trend', fontsize=14, fontweight='bold')
                ax2.grid(True, alpha=0.3, axis='y')
                plt.setp(ax2.xaxis.get_majorticklabels(), rotation=45)
            
            plt.tight_layout()
            
            # Save chart
            chart_path = os.path.join(self.chart_folder, 'user_distribution_chart.png')
            plt.savefig(chart_path, dpi=self.analytics_config['chart_dpi'], bbox_inches='tight')
            plt.close()
            
            logger.info(f"✓ User distribution chart generated: {chart_path}")
            return 'user_distribution_chart.png'
            
        except Exception as e:
            logger.error(f"Error generating user distribution chart: {e}")
            return None
    
    def generate_system_health_chart(self):
        """Generate system health metrics chart"""
        try:
            stats = self._get_system_health()
            
            if not stats:
                return None
            
            # Create figure
            fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(12, 10))
            
            # CPU Usage gauge
            self._draw_gauge(ax1, stats.get('cpu_usage_percent', 0), 
                           'CPU Usage', '%', [0, 50, 80, 100])
            
            # Memory Usage gauge
            self._draw_gauge(ax2, stats.get('memory_usage_percent', 0),
                           'Memory Usage', '%', [0, 60, 80, 100])
            
            # Disk Usage gauge
            self._draw_gauge(ax3, stats.get('disk_usage_percent', 0),
                           'Disk Usage', '%', [0, 70, 90, 100])
            
            # Database info
            ax4.axis('off')
            db_info = [
                f"Database: {'Connected ✓' if stats.get('database_connected') else 'Disconnected ✗'}",
                f"Size: {stats.get('database_size', 'N/A')}",
                f"Memory: {stats.get('memory_used_mb', 0):.0f} / {stats.get('memory_total_mb', 0):.0f} MB",
                f"Disk: {stats.get('disk_used_gb', 0):.1f} / {stats.get('disk_total_gb', 0):.1f} GB"
            ]
            y_pos = 0.8
            for info in db_info:
                ax4.text(0.1, y_pos, info, fontsize=13, verticalalignment='top')
                y_pos -= 0.2
            ax4.set_title('System Information', fontsize=14, fontweight='bold', pad=20)
            
            plt.tight_layout()
            
            # Save chart
            chart_path = os.path.join(self.chart_folder, 'system_health_chart.png')
            plt.savefig(chart_path, dpi=self.analytics_config['chart_dpi'], bbox_inches='tight')
            plt.close()
            
            logger.info(f"✓ System health chart generated: {chart_path}")
            return 'system_health_chart.png'
            
        except Exception as e:
            logger.error(f"Error generating system health chart: {e}")
            return None
    
    def _draw_gauge(self, ax, value, title, unit, thresholds):
        """Draw a gauge chart"""
        # Define colors
        colors = ['#28a745', '#ffc107', '#fd7e14', '#dc3545']
        
        # Create gauge segments
        theta = np.linspace(0, np.pi, 100)
        
        for i in range(len(thresholds) - 1):
            start_angle = np.pi * (1 - thresholds[i] / 100)
            end_angle = np.pi * (1 - thresholds[i + 1] / 100)
            theta_segment = np.linspace(start_angle, end_angle, 20)
            ax.fill_between(theta_segment, 0, 1, color=colors[i], alpha=0.3)
        
        # Draw needle
        angle = np.pi * (1 - value / 100)
        ax.plot([angle, angle], [0, 0.9], 'k-', linewidth=3)
        ax.plot(angle, 0.9, 'ko', markersize=8)
        
        # Set limits and remove axes
        ax.set_xlim(0, np.pi)
        ax.set_ylim(0, 1)
        ax.axis('off')
        
        # Add title and value
        ax.text(np.pi / 2, -0.1, title, ha='center', fontsize=12, fontweight='bold')
        ax.text(np.pi / 2, 0.5, f'{value:.1f}{unit}', ha='center', fontsize=16, fontweight='bold')
    
    def generate_all_charts(self):
        """Generate all analytics charts"""
        charts = {}
        
        charts['authentication'] = self.generate_authentication_chart()
        charts['file_access'] = self.generate_file_access_chart()
        charts['user_distribution'] = self.generate_user_distribution_chart()
        charts['system_health'] = self.generate_system_health_chart()
        
        return charts


# Singleton instance
analytics = Analytics()


def get_system_statistics():
    """Get system statistics"""
    return analytics.get_system_statistics()


def generate_all_charts():
    """Generate all charts"""
    return analytics.generate_all_charts()