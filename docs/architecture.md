# Architecture

The architecture implements a distributed pub-sub system across two network zones: edge (in-vehicle) and cloud. These zones communicate through dedicated Zenoh routers that bridge local networks and enable secure, reliable message exchange.

## Topology Diagram

![image](images/architecture.png)

## Overview

- **Edge Zone**: Represents in-vehicle services and sensors that generate V2X (Vehicle-to-Everything) telemetry and commands
- **Cloud Zone**: Represents cloud services that receive telemetry, store data, and send firmware updates or diagnostics back to vehicles
- **Routers**: Zenoh routers act as message brokers within each zone, with inter-router connectivity enabling edge-to-cloud communication
- **Services**: Both edge and cloud services run in client mode, connecting to their respective routers via the Zenoh protocol

