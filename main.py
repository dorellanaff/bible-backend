from api.index import app


if __name__ == "__main__":
  #app.run(debug=True, host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))
  app.run(debug=False, host="0.0.0.0", port=5001)
  #app.run()
  
'''
if __name__ == "__main__":
    context = (
        "/etc/letsencrypt/live/bible-daniel.ddns.net/fullchain.pem",
        "/etc/letsencrypt/live/bible-daniel.ddns.net/privkey.pem"
    )
    app.run(host="0.0.0.0", port=5001, ssl_context=context)
'''

