from flask import Flask, render_template

app = Flask(__name__)


@app.route("/")
def pocetna():
    return render_template("pocetna.html")


if __name__ == "__main__":
    app.run(debug=True)
