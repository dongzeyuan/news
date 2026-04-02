# -*- coding: utf-8 -*-
import os
import sys

# 激活虚拟环境
os.chdir(r'd:\Dev\projects\province_news')
os.system(r'd:\Dev\projects\province_news\venv\Scripts\python.exe -c "from web.app import app; print(\"OK\")"')