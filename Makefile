.PHONY: install run run-full test sql clean

install:
	pip install -r requirements.txt && pip install -e .

run:            ## run on the bundled 6,000-row sample
	PYTHONPATH=src python -m telematics_etl --charts docs/images

run-full:       ## run on the full dataset: make run-full INPUT=data/raw/dataset.xlsx
	PYTHONPATH=src python -m telematics_etl --input $(INPUT) --charts docs/images

test:
	PYTHONPATH=src:. python -m unittest discover -s tests -v

sql:
	sqlite3 -header -column data/processed/telematics.db < sql/analysis_queries.sql

clean:
	rm -rf data/processed/*.db data/processed/*.csv data/processed/*.parquet
