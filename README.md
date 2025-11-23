# Project Setup Guide

## Prerequisites

- Make sure **Docker** is installed on your machine.

## Environment Configuration

To run the project, create a `.env` file in the root directory with the
following variables:

- **`REGIONS_AMOUNT`** and **`GREENHOUSES_AMOUNT`** --- define the
  number of regions and the number of greenhouses within each region.
- **`API_USERNAME`** and **`API_PASSWORD`** --- specify the
  credentials used across all services.
- **`MISS_PROBABILITY`** and **`ANOMALY_PROBABILITY`** --- configure
  the probability of `None` values and outliers. These variables are
  applied within all endpoints of the greenhouse service.
- **`DEBUG`** --- In debug mode, the evaluation service responds within
  5-6 seconds instead of the typical 15 minutes in production.

## Running the Application

Start the application using the following command:

``` bash
docker compose up -d --build
```

## Database Migrations

All migrations are automatically applied during the startup of the
control service.

## Accessing the Control Service

Open your browser and navigate to:

    http://localhost:8000/docs

Use `API_USERNAME` as the login and `API_PASSWORD` as the password.

## Control Service Endpoints

All available endpoints of the control service can be found under the
**"greenhouses"** section.
