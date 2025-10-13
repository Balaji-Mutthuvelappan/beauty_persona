#!/usr/bin/env python
# coding: utf-8

# In[3]:


from datetime import datetime, timedelta
import holidays
from govuk_bank_holidays.bank_holidays import BankHolidays
from datetime import datetime, timedelta

def get_black_friday(year):
    # Find the last Friday of November
    nov_30 = datetime(year, 11, 30)
    while nov_30.weekday() != 4:  # 4 = Friday
        nov_30 -= timedelta(days=1)
    return nov_30

def get_wed_to_wed_range(year):
    # Get Black Friday and start from the Wednesday before (2 days earlier)
    black_friday = get_black_friday(year)
    start_date = black_friday - timedelta(days=2)  # Wednesday before Black Friday
    return [start_date + timedelta(days=i) for i in range(7)]


def holiday_list():
    # Years to process
    # years = [2023, 2024, 2025, 2026, 2027, 2028, 2029,2030,]
    years = list(range(2023, 2031))
    
    # Initialize UK holidays with holidays library
    uk_holidays_lib = holidays.UnitedKingdom(years=years, observed=True)
    
    # Initialize govuk-bank-holidays
    bank_holidays = BankHolidays()
    
    # Collect data
    data = []
    
    # Add Black Friday/Cyber Week ranges
    for year in years:
        date_range = get_wed_to_wed_range(year)
        black_friday = get_black_friday(year)
        cyber_monday = black_friday + timedelta(days=3)  # Cyber Monday is 3 days after Black Friday
        for i, date in enumerate(date_range):
            date_str = date.strftime("%Y-%m-%d")
            # Check if date is a bank holiday in govuk-bank-holidays
            govuk_holiday = next((h['title'] for h in bank_holidays.get_holidays(division='england-and-wales') if h['date'] == date_str), None)
            if govuk_holiday:
                event = govuk_holiday  # Prioritize govuk-bank-holidays
            else:
                # Check holidays library as fallback
                date_as_date = date.date()
                if date_as_date in uk_holidays_lib:
                    event = uk_holidays_lib.get(date_as_date)
                else:
                    # Assign Black Friday, Cyber Monday, or Cyber Week
                    event = "Black Friday" if date == black_friday else "Cyber Monday" if date == cyber_monday else "Cyber Week"
            data.append({"Date": date_str, "Event": event})
    
    # Add remaining bank holidays from govuk-bank-holidays
    for holiday in bank_holidays.get_holidays(division='england-and-wales'):
        date_str = holiday['date']
        if not any(d["Date"] == date_str for d in data):
            data.append({"Date": date_str, "Event": holiday['title']})
    
    # Add remaining holidays from holidays library (if not already included)
    for date, name in uk_holidays_lib.items():
        date_str = date.strftime("%Y-%m-%d")
        if not any(d["Date"] == date_str for d in data):
            data.append({"Date": date_str, "Event": name})
    
    # Create DataFrame named uk_holidays
    uk_holidays = pd.DataFrame(data)
    
    # Sort by date and remove duplicates (if any)
    uk_holidays['Date'] = pd.to_datetime(uk_holidays['Date'])
    uk_holidays = uk_holidays.drop_duplicates(subset=['Date']).sort_values(by='Date').reset_index(drop=True)
    uk_holidays['Date'] = uk_holidays['Date'].dt.strftime('%Y-%m-%d')

    uk_holidays['Cyber_Non_Cyber'] =np.where(uk_holidays['Event'].isin(['Cyber Monday','Black Friday','Cyber Week']),'Cyber','Other_holidays')

    return uk_holidays

# # Save to CSV
# uk_holidays.to_csv('uk_holidays_with_govuk_and_black_friday_2023_2029.csv', index=False)

# # Print the DataFrame
# print("Full UK Holidays DataFrame (2023–2029):")
# print(uk_holidays)


# In[ ]:




