# Digital Twin: CSTR Chemical Reactor

A real-time **Digital Twin** simulation of a Continuous Stirred Tank Reactor (CSTR), built with Python and Panda3D. 

This project demonstrates **Process Control**, **Chemical Kinetics**, and **3D Visualization** by simulating an exothermic reaction ($A \rightarrow B$) with Arrhenius dynamics.

## 🚀 Features
- **Physics Simulation**: Solves mass and energy balance differential equations in real-time.
- **Thermodynamic Modeling**: Simulates **Thermal Runaway** using the Arrhenius equation:
  $$k = A \cdot e^{\frac{-E_a}{R \cdot T}}$$
- **Process Control**: Implements a custom **PID Controller** to regulate cooling jacket flow.
- **SCADA Dashboard**: Interactive UI to control Feed Temperature, Concentration, and Valve position.
- **Dynamic Visualization**: 
  - Glass reactor with transparency attributes.
  - Fluid color gradients representing temperature changes (White $\rightarrow$ Red).
  - Reactive piping that changes color based on inlet/outlet temperatures.

## 🛠️ Installation
1. Clone the repository:
   ```bash
   git clone [https://github.com/SrfttnGngr/chemical_reactor_3d.git](https://github.com/SrfttnGngr/chemical_reactor_3d.git)