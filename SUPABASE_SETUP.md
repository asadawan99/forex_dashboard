# Forex Dashboard - Supabase Integration Setup

This guide will help you connect your Forex Dashboard to Supabase PostgreSQL database.

## 🚀 Quick Setup

### 1. Install Dependencies
```bash
cd forex_dashboard
python setup.py
```

### 2. Test Connection
```bash
python test_connection.py
```

### 3. Run the Application
```bash
python app.py
```

## 📋 Configuration

The application uses the following environment variables (stored in `config.env`):

- `SUPABASE_URL`: Your Supabase project URL
- `SUPABASE_KEY`: Your Supabase anonymous key
- `DATABASE_URL`: PostgreSQL connection string
- `TWELVE_DATA_API_KEY`: API key for forex data
- `SECRET_KEY`: Flask secret key

## 🔧 Database Schema

The application creates the following tables in Supabase:

- `zone`: Supply and demand zones
- `alert`: Price alerts
- `setting`: User settings
- `cot_data`: Commitment of Traders data
- `csi_data`: Currency Strength Index data
- `pulse_score`: Trend strength scores
- `endogenous_factor`: Economic factors
- `exogenous_factor`: Global factors
- `price_data`: Historical price data

## 🧪 Testing

### Test Database Connection
Visit: `http://localhost:5000/api/db-test`

### Test Flask API
Visit: `http://localhost:5000/api/test`

## 🔍 Troubleshooting

### Common Issues

1. **Connection Failed**: Check your Supabase credentials in `config.env`
2. **Missing Dependencies**: Run `python setup.py` to install requirements
3. **Database Errors**: Ensure your Supabase database is accessible

### Debug Mode

Run the application in debug mode to see detailed error messages:
```bash
python app.py
```

## 📊 Features

- ✅ PostgreSQL database with Supabase
- ✅ Real-time data updates
- ✅ Email alerts
- ✅ Dashboard with charts
- ✅ Supply/Demand zones
- ✅ COT data analysis
- ✅ Currency strength index
- ✅ Economic factors tracking

## 🔐 Security Notes

- Never commit your `config.env` file to version control
- Use environment variables for sensitive data
- Regularly rotate your API keys
- Monitor your Supabase usage

## 📞 Support

If you encounter issues:

1. Check the console output for error messages
2. Verify your Supabase credentials
3. Ensure all dependencies are installed
4. Test the connection with `python test_connection.py` 