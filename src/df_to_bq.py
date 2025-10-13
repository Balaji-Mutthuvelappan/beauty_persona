#!/usr/bin/env python
# coding: utf-8

# In[ ]:


# -*- coding: utf-8 -*-
"""
Created on Mon Feb 19 11:19:54 2024

@author: aryagoc
"""
import os
from bigquery_ops import BigQueryLoader
from google.oauth2 import service_account
import pandas as pd


#key_path = 'C:\Users\Balaji.Muthuvelapp77\OneDrive - THG\DESKTOP\Adhoc Task\Propensity Model\Toolbox\agile-bonbon-662-53c306e3dce7.json'
#key_path = "C:\\Users\\Balaji.Muthuvelapp77\\OneDrive - THG\\DESKTOP\\Adhoc Task\\Propensity Model\\Toolbox\\agile-bonbon-662-53c306e3dce7.json"



key_path = r'key.json'
#key_path = "C:\\Users\\Balaji.Muthuvelapp77\\OneDrive - THG\\DESKTOP\\Adhoc Task\\Propensity Model\\Toolbox\\agile-bonbon-662-53c306e3dce7.json"

credentials = service_account.Credentials.from_service_account_file(key_path)
PROJECT = 'thg-beauty'

bq_loader = BigQueryLoader(PROJECT, credentials)

def df_to_bq_customer_persona(model_results_table_name,final_data):
    """ this query will append new data """
  
    bq_loader.nero_to_bq(final_data, model_results_table_name, if_exists='append')

# os.chdir(original_dir)








