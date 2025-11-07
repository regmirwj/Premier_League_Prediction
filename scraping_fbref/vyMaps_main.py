import requests as req
import json
import re
import math
from bs4 import BeautifulSoup
import pandas as pd
import math



baseurl = 'https://vymaps.com/NP'
area = ['Bagmati', 'Central', 'Eastern', 'Gandaki', 'Karnali', 'Lumbini', 'Mid-Western', 'Other', 'Province-No-1', 'Sudurpashchim', 'Western', 'Province-No-2']



for i in range(len(area)):
    scraping_area_url = f'{baseurl}/{area[i]}'
    print(scraping_area_url)
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:88.0) Gecko/20100101 Firefox/88.0',
    }



    # my_categories = ["Baby & Children's Clothing Store", "Baby Goods/Kids Goods", "Beauty",
    #     "Beauty Salon", "Beauty Store", "Beauty Supplier", "Beauty Supply Store",
    #     "Commercial Chemist", "Chemist",
    #     "Commercial Department store", 'Commercial Discount store', 'Commercial Health and beauty', 'Commercial Health and beauty Herbalist', 'Commercial Health and beauty Medical supply',
    #     "Commercial Health and beauty Optician", "Convenience Store", "Cosmetic & Personal Care", "Cosmetics Store", "Cosmetics", 'Department Store',
    #     'Discount Store', 'E-commerce Website', 'Grocery Or Supermarket', 'Grocery Store', 'Hair Care', 'Hair Salon', 'Health/Beauty',
    #     'Lingerie & Underwear Store', 'Market', 'Maternity Clinic', 'Maternity & Nursing Clothing Store', 'Medical Center', 'Medical & Health', 'Medical Supply Store',
    #     'Outlet Store', 'Pharmacy', 'Pharmacy / Drugstore', 'Pregnancy Care Center', 'Preschool', 'Shopping & Retail', 'Shopping Service', 'Supermarket',
    #     "Wholesale Grocer", "Women's Health Clinic", 'Kindergarten',
    # ]
    
    my_categories = [
        'Automotive', 
        'Automotive Customization Shop', 
        'Automotive Leasing Service', 
        'Automotive Registration Center', 
        'Automotive Restoration Service', 
        'Automotive Service', 
        'Automotive Storage Facility', 
        'Auto Detailing Service', 
        'Automotive Body Shop',
        'Automotive Dealer',
        'Automotive Manufacturer', 
        'Automotive Repair Shop', 
        'Automotive Store', 
        'Automotive Wholesaler', 
        'Automotive Shop', 
        'Automotive Parts Store', 
        'Automotive Dealership', 
        'Automotive Consultant',
    ]



    heading = ''
    cat_url = []
    total_records = 0
    items_per_page = 50
    ttl_num_of_pages = []

    store_url = []
    for i in range(len(my_categories)):
        a = my_categories[i].lower().replace(' ','-')
        b = a.replace('&','').replace('--','-').replace("'",'-').replace('(','').replace(')','').replace('/','-').replace('---','-')
        
        category_crawling_url = f"{scraping_area_url}/{b}"

        total_number_of_pages = req.get(category_crawling_url)
        ttl_number_of_pages_soup = BeautifulSoup(total_number_of_pages.content, 'html.parser')
        last_page_number_html = ttl_number_of_pages_soup.find_all('div', class_='twelve columns')[4]
        ttl_num_of_pages_b_tag_text = last_page_number_html.find_all('b')[0]
        ttl_num_of_pages_b_tag_text_arr = str(ttl_num_of_pages_b_tag_text).split()
        total_records = int(ttl_num_of_pages_b_tag_text_arr[1].replace(',',''))


        if(total_records>0):
            total_number_of_pages_to_crawl = math.ceil(total_records/items_per_page)
            no_of_pages= total_number_of_pages_to_crawl
            ttl_num_of_pages.append(no_of_pages)
            for i in range(no_of_pages):
                u = f'{category_crawling_url}/{i}'
                go_to_category_pagination_url = BeautifulSoup(req.get(u).content, 'html.parser').find_all('div', class_='six')
                for i in go_to_category_pagination_url:
                    for j in i.find_all('p'):
                        st_url = j.find('a', href=True)
                        if(st_url!=None):
                            store_url.append(st_url['href'])



    for i in range(len(store_url)):
        # go_to_category_pagination_url = BeautifulSoup(req.get(store_url[i]).content, 'lxml')
        go_to_place_link = BeautifulSoup(req.get(store_url[i]).content, 'lxml')
        table = go_to_place_link.find('table')
        try:
            sn = go_to_place_link.find_all('div', class_='twelve columns')[3]
            snn = sn.find('h1')
            st_nm = snn.find('b').text
        except:
            st_nm = 'N/A'
        

        print(f'Scraping Store Info Of: {store_url[i]}, {st_nm}')
        
        try:
            place_type = table.tbody.find_all('tr')[0].text.replace('Place Types :', '').replace(' ', '').replace(' ', '/').replace(',','/')
        except:
            place_type = 'N/A'
        try:
            address = table.tbody.find_all('tr')[1].text.replace('Address :', '').replace(' ', '').replace(',', '/')
        except:
            address = 'N/A'
        try:
            coordinates = table.tbody.find_all('tr')[2].text.replace('Coordinate :', '').replace(' ', '').replace(',','-')
        except:
            coordinates = 'N/A'
        try:
            phone = table.tbody.find_all('tr')[3].text.replace('Phone :', '').replace(' ', '')
        except:
            phone = 'N/A'
        try:
            email = table.tbody.find_all('tr')[4].text.replace('Email :', '').replace(' ', '')
            if(email==""):
                email="N/A"
        except:
            email = 'N/A'
        try:
            social = table.tbody.find_all('tr')[6].find('a', href=True)['href']
        except:
            social = 'N/A'
        try:
            website = table.tbody.find_all('tr')[7].text.replace('Website :', '').replace(' ', '')
        except:
            website = 'N/A'

        
        # heading += st_nm+","+place_type+','+address+','+coordinates+','+phone+','+email+','+social+','+website+'\n'


        print('Saving Into File')
        with open('automotive_data'+'.csv','a') as f:
            f.write(st_nm+","+place_type+','+address+','+coordinates+','+phone+','+email+','+social+','+website+'\n')
    print("Data Scrapped And Saved Succesfully!!!")      




