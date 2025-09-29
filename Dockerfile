FROM nstrumenta/developer:3.1.43

# Copy all requirements files
COPY requirements.txt .
COPY requirements_dev.txt .
COPY requirements_full.txt .

# Install all dependencies
RUN pip install -r requirements.txt
RUN pip install -r requirements_dev.txt  
RUN pip install -r requirements_full.txt