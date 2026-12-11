# gunicorn читает этот файл сам из рабочей папки.
# Без строки запроса и Referer: в них координаты жителей.
access_log_format = '%(h)s %(t)s "%(m)s %(U)s" %(s)s %(b)s %(L)ss'
