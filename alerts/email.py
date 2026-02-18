import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
import os

def send_email_alert(to_email, subject, message):
    """
    Send email alert using SMTP
    
    Args:
        to_email (str): Recipient email address
        subject (str): Email subject
        message (str): Email message body
    """
    try:
        # Email configuration (replace with your SMTP settings)
        smtp_server = os.getenv('SMTP_SERVER', 'smtp.gmail.com')
        smtp_port = int(os.getenv('SMTP_PORT', '587'))
        smtp_username = os.getenv('SMTP_USER', 'your-email@gmail.com')
        smtp_password = os.getenv('SMTP_PASS', 'your-app-password')
        
        # Create message
        msg = MIMEMultipart()
        msg['From'] = smtp_username
        msg['To'] = to_email
        msg['Subject'] = f"Forex Dashboard Alert: {subject}"
        
        # Create HTML message
        html_message = f"""
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; }}
                .alert {{ 
                    background-color: #f8f9fa; 
                    border: 1px solid #dee2e6; 
                    border-radius: 5px; 
                    padding: 20px; 
                    margin: 10px 0; 
                }}
                .header {{ 
                    background-color: #007bff; 
                    color: white; 
                    padding: 10px; 
                    border-radius: 5px; 
                    margin-bottom: 15px; 
                }}
                .info {{ 
                    background-color: #e9ecef; 
                    padding: 10px; 
                    border-radius: 3px; 
                    margin: 5px 0; 
                }}
                .timestamp {{ 
                    color: #6c757d; 
                    font-size: 12px; 
                    margin-top: 15px; 
                }}
            </style>
        </head>
        <body>
            <div class="header">
                <h2>🚨 Forex Trading Alert</h2>
            </div>
            <div class="alert">
                <h3>{subject}</h3>
                <div class="info">
                    {message.replace(chr(10), '<br>')}
                </div>
                <div class="timestamp">
                    Sent at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
                </div>
            </div>
        </body>
        </html>
        """
        
        msg.attach(MIMEText(html_message, 'html'))
        
        # Send email
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(smtp_username, smtp_password)
        text = msg.as_string()
        server.sendmail(smtp_username, to_email, text)
        server.quit()
        
        print(f"Email alert sent to {to_email}: {subject}")
        return True
        
    except Exception as e:
        print(f"Failed to send email alert: {str(e)}")
        # For development, just print the message
        print(f"Would send email to {to_email}")
        print(f"Subject: {subject}")
        print(f"Message: {message}")
        return False

def send_telegram_alert(bot_token, chat_id, message):
    """
    Send Telegram alert (optional)
    
    Args:
        bot_token (str): Telegram bot token
        chat_id (str): Telegram chat ID
        message (str): Alert message
    """
    try:
        import requests
        
        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        data = {
            'chat_id': chat_id,
            'text': f"🚨 Forex Alert:\n\n{message}",
            'parse_mode': 'HTML'
        }
        
        response = requests.post(url, data=data)
        
        if response.status_code == 200:
            print(f"Telegram alert sent to chat {chat_id}")
            return True
        else:
            print(f"Failed to send Telegram alert: {response.text}")
            return False
            
    except Exception as e:
        print(f"Failed to send Telegram alert: {str(e)}")
        return False

def format_alert_message(alert_type, data):
    """
    Format alert message based on type
    
    Args:
        alert_type (str): Type of alert
        data (dict): Alert data
    """
    if alert_type == 'zone_entry':
        return f"""
        <strong>Zone Entry Alert</strong><br>
        Pair: {data.get('pair', 'N/A')}<br>
        Zone Type: {data.get('zone_type', 'N/A')}<br>
        Entry Price: {data.get('entry_price', 'N/A')}<br>
        Stop Loss: {data.get('sl', 'N/A')}<br>
        Take Profit: {data.get('tp', 'N/A')}<br>
        Position Size: {data.get('position_size', 'N/A')}
        """
    
    elif alert_type == 'divergence':
        return f"""
        <strong>Divergence Alert</strong><br>
        Pair: {data.get('pair', 'N/A')}<br>
        Divergence Type: {data.get('divergence_type', 'N/A')}<br>
        Timeframe: {data.get('timeframe', 'N/A')}<br>
        Current Price: {data.get('current_price', 'N/A')}
        """
    
    elif alert_type == 'csi_extreme':
        return f"""
        <strong>CSI Extreme Alert</strong><br>
        Currency: {data.get('currency', 'N/A')}<br>
        Strength: {data.get('strength', 'N/A')}<br>
        Timeframe: {data.get('timeframe', 'N/A')}<br>
        Condition: {data.get('condition', 'N/A')}
        """
    
    else:
        return f"Alert: {data}" 