from flask import Flask, render_template_string, request, redirect, url_for, send_from_directory
from flask_mysqldb import MySQL
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'secret123'

# Konfigurasi database MySQL
app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'  
app.config['MYSQL_PASSWORD'] = '051101'  
app.config['MYSQL_DB'] = 'crud_upload_db'
app.config['UPLOAD_FOLDER'] = os.path.join(os.getcwd(), 'uploads')  # pastikan path absolut
app.config['ALLOWED_EXTENSIONS'] = ('png', 'jpg', 'jpeg', 'gif')

mysql = MySQL(app)

# Buat folder uploads jika belum ada
if not os.path.exists(app.config['UPLOAD_FOLDER']):
    os.makedirs(app.config['UPLOAD_FOLDER'])

# Fungsi untuk memeriksa ekstensi file
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']


# =============================
# HALAMAN UTAMA
# =============================
@app.route('/')
def index():
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM stok")
    data = cur.fetchall()
    cur.close()

    html_template = '''
    <!DOCTYPE html>
    <html lang="id">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Daftar Produk UMKM</title>
        <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    </head>
    <body class="bg-light">
        <div class="container mt-5">
            <div class="card shadow p-4">
                <h2 class="text-center mb-4 fw-bold">Daftar Produk UMKM</h2>
                <div class="mb-3">
                    <a href="{{ url_for('add_file') }}" class="btn btn-primary">Tambah Produk</a>
                </div>
                <table class="table table-bordered table-striped align-middle text-center">
                    <thead class="table-secondary">
                        <tr>
                            <th>Kode Barang</th>
                            <th>Nama Barang</th>
                            <th>Harga Barang</th>
                            <th>Foto Barang</th>
                            <th>Aksi</th>
                        </tr>
                    </thead>
                    <tbody>
                        {% for row in files %}
                        <tr>
                            <td>{{ row[0] }}</td>
                            <td>{{ row[1] }}</td>
                            <td>{{ row[2] }}</td>
                            <td>
                                {% if row[3] %}
                                    <img src="{{ url_for('uploaded_file', filename=row[3]) }}" 
                                         alt="Foto Barang" width="100" height="100"
                                         class="rounded shadow-sm">
                                {% else %}
                                    <span class="text-muted">Tidak ada gambar</span>
                                {% endif %}
                            </td>
                            <td>
                                <a href="{{ url_for('edit_file', id=row[0]) }}" class="btn btn-warning btn-sm me-1">Edit</a>
                                <a href="{{ url_for('delete_file', id=row[0]) }}" 
                                   class="btn btn-danger btn-sm"
                                   onclick="return confirm('Yakin ingin menghapus produk ini?')">Delete</a>
                            </td>
                        </tr>
                        {% else %}
                        <tr>
                            <td colspan="5" class="text-center text-muted">Belum ada data produk</td>
                        </tr>
                        {% endfor %}
                    </tbody>
                </table>
            </div>
        </div>
    </body>
    </html>
    '''
    return render_template_string(html_template, files=data)


# =============================
# ROUTE UNTUK TAMPILKAN GAMBAR
# =============================
@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)


# =============================
# TAMBAH PRODUK
# =============================
@app.route('/add', methods=['GET', 'POST'])
def add_file():
    if request.method == 'POST':
        kode = request.form['kode']
        nama = request.form['nama']
        harga = request.form['harga']
        file = request.files['file']

        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

            cur = mysql.connection.cursor()
            cur.execute("INSERT INTO stok (kode, nama, harga, filename) VALUES (%s, %s, %s, %s)",
                        (kode, nama, harga, filename))
            mysql.connection.commit()
            cur.close()
            return redirect(url_for('index'))

    return '''
    <h3>Tambah Produk</h3>
    <form method="POST" enctype="multipart/form-data">
        <label>Kode Barang:</label><br>
        <input type="text" name="kode"><br><br>
        <label>Nama Barang:</label><br>
        <input type="text" name="nama"><br><br>
        <label>Harga Barang:</label><br>
        <input type="number" name="harga"><br><br>
        <label>Foto Barang:</label><br>
        <input type="file" name="file"><br><br>
        <button type="submit">Simpan</button>
    </form>
    '''


# =============================
# HAPUS PRODUK
# =============================
@app.route('/delete/<id>')
def delete_file(id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT filename FROM stok WHERE kode = %s", (id,))
    file_data = cur.fetchone()
    if file_data:
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], file_data[0])
        if os.path.exists(file_path):
            os.remove(file_path)
        cur.execute("DELETE FROM stok WHERE kode = %s", (id,))
        mysql.connection.commit()
    cur.close()
    return redirect(url_for('index'))


# =============================
# EDIT PRODUK
# =============================
@app.route('/edit/<id>', methods=['GET', 'POST'])
def edit_file(id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM stok WHERE kode = %s", (id,))
    file_data = cur.fetchone()

    if request.method == 'POST':
        kode = request.form['kode']
        nama = request.form['nama']
        harga = request.form['harga']
        new_file = request.files['file']

        filename = file_data[3]
        if new_file and allowed_file(new_file.filename):
            if os.path.exists(os.path.join(app.config['UPLOAD_FOLDER'], filename)):
                os.remove(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            filename = secure_filename(new_file.filename)
            new_file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

        cur.execute("UPDATE stok SET kode=%s, nama=%s, harga=%s, filename=%s WHERE kode=%s",
                    (kode, nama, harga, filename, id))
        mysql.connection.commit()
        cur.close()
        return redirect(url_for('index'))

    cur.close()
    return f'''
    <h3>Edit Produk</h3>
    <form method="POST" enctype="multipart/form-data">
        <label>Kode Barang:</label><br>
        <input type="text" name="kode" value="{file_data[0]}"><br><br>
        <label>Nama Barang:</label><br>
        <input type="text" name="nama" value="{file_data[1]}"><br><br>
        <label>Harga Barang:</label><br>
        <input type="number" name="harga" value="{file_data[2]}"><br><br>
        <label>Foto Barang (kosongkan jika tidak diganti):</label><br>
        <input type="file" name="file"><br><br>
        <button type="submit">Simpan Perubahan</button>
    </form>
    '''


if __name__ == '__main__':
    app.run(debug=True)
