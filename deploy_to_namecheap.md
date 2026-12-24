# Deployment Guide for Dark Work Homepage to Namecheap.com

## Prerequisites
- A Namecheap hosting account with cPanel and Python support (Phusion Passenger).
- Git repository or uploaded project files.

## Steps for Namecheap cPanel Setup

1. **Log in to cPanel**:
   - Access your Namecheap cPanel dashboard.

2. **Set Up Python App**:
   - Navigate to **Software** -> **Setup Python App**.
   - Click **Create Application**.
   - **Python version**: Select Python 3.10 or higher.
   - **Application root**: Enter your application folder name (e.g., `homepage` or `public_html/homepage`).
   - **Application URL**: Select your domain and path.
   - **Application startup file**: `passenger_wsgi.py`.
   - **Application Entry point**: `application`.
   - Click **Create**.

3. **Upload / Clone Project**:
   - Upload all project files to your application root directory (ensuring `passenger_wsgi.py`, `src/`, `requirements.txt`, etc. are in place).
   - Alternatively, clone your Git repository into the application root.

4. **Install Dependencies**:
   - In the **Setup Python App** interface, use the virtual environment command provided or run in terminal/SSH:
     ```bash
     source /home/USERNAME/virtualenv/homepage/3.10/bin/activate
     pip install -r requirements.txt
     ```
   - (The provided `passenger_wsgi.py` automatically detects virtualenv site-packages in standard Namecheap/cPanel locations).

5. **Configure WSGI & Passenger**:
   - Ensure `passenger_wsgi.py` is in the application root directory. It is pre-configured to add `src/` to `sys.path` and import `app as application`.
   - Ensure `.htaccess` in the application root and `public_html` contains the Phusion Passenger rewrite rules (automatically handled by `make deploy-namecheap` or provided `.htaccess`).

6. **Restart Application**:
   - In cPanel **Setup Python App**, click **Restart**.
   - Or touch `tmp/restart.txt`:
     ```bash
     mkdir -p tmp
     touch tmp/restart.txt
     ```

7. **Verify**:
   - Visit your domain to verify that the application loads successfully.
