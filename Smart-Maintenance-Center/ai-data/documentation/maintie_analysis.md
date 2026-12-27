# MaintIE Dataset Analysis

## 1. Dataset Overview

- Records: 1076
- Entities: 3397
- Relations: 2341
- Distinct entity types: 155
- Distinct relation types: 6

## 2. Entity Distribution

| Type | Count | Percentage |
|---|---:|---:|
| `Activity/MaintenanceActivity/Replace` | 347 | 10.21% |
| `State/UndesirableState/FailedState` | 215 | 6.33% |
| `State/UndesirableState` | 178 | 5.24% |
| `Process/UndesirableProcess` | 146 | 4.30% |
| `Activity/MaintenanceActivity/Repair` | 128 | 3.77% |
| `PhysicalObject/GuidingObject/ClosedEnclosureGuidingObject` | 120 | 3.53% |
| `PhysicalObject/DrivingObject/FluidPoweredDrivingObject` | 119 | 3.50% |
| `PhysicalObject/GuidingObject/MechanicalEnergyGuidingObject` | 115 | 3.39% |
| `PhysicalObject/TransformingObject/MechanicalEnergyTransformingObject` | 97 | 2.86% |
| `PhysicalObject/ProtectingObject/WearProtectingObject` | 77 | 2.27% |
| `Activity/MaintenanceActivity/Inspect` | 76 | 2.24% |
| `PhysicalObject/GeneratingObject/LiquidFlowGeneratingObject` | 72 | 2.12% |
| `PhysicalObject/HoldingObject/StructuralSupportingObject` | 70 | 2.06% |
| `PhysicalObject/DrivingObject/ElectromagneticRotationalDrivingObject` | 62 | 1.83% |
| `PhysicalObject/DrivingObject/CombustionEngine` | 55 | 1.62% |
| `PhysicalObject/GeneratingObject/GaseousFlowGeneratingObject` | 53 | 1.56% |
| `PhysicalObject/EmittingObject/ElectricCoolingObject` | 49 | 1.44% |
| `Activity/MaintenanceActivity/Service` | 48 | 1.41% |
| `PhysicalObject/RestrictingObject/MovementRestrictingObject` | 46 | 1.35% |
| `State/UndesirableState/DegradedState` | 45 | 1.32% |
| `PhysicalObject/MatterProcessingObject/MechanicalSeparatingObject` | 43 | 1.27% |
| `PhysicalObject/ControllingObject/MechanicalMovementControllingObject` | 40 | 1.18% |
| `PhysicalObject/HoldingObject/JointingObject` | 38 | 1.12% |
| `PhysicalObject/EmittingObject/LightObject` | 35 | 1.03% |
| `PhysicalObject/HoldingObject/FasteningObject` | 34 | 1.00% |
| `PhysicalObject/ControllingObject/SpaceAccessObject` | 33 | 0.97% |
| `Activity/MaintenanceActivity/Diagnose` | 32 | 0.94% |
| `Property/UndesirableProperty` | 32 | 0.94% |
| `PhysicalObject/MatterProcessingObject/GrindingAndCrushingObject` | 31 | 0.91% |
| `PhysicalObject/HoldingObject/EnclosingObject` | 31 | 0.91% |
| `Activity/SupportingActivity/Assemble` | 31 | 0.91% |
| `PhysicalObject/StoringObject/EnclosedStationaryStoringObject` | 30 | 0.88% |
| `PhysicalObject/EmittingObject/ThermalCoolingObject` | 28 | 0.82% |
| `PhysicalObject/CoveringObject/InfillingObject` | 27 | 0.79% |
| `PhysicalObject/PresentingObject/AcousticDevice` | 26 | 0.77% |
| `PhysicalObject/StoringObject/MoveableStoringObject` | 25 | 0.74% |
| `PhysicalObject/GuidingObject/ElectricEnergyGuidingObject` | 20 | 0.59% |
| `Activity/SupportingActivity/Perform` | 20 | 0.59% |
| `PhysicalObject/MatterProcessingObject/ForceSeparatingObject` | 19 | 0.56% |
| `Activity/SupportingActivity/Modify` | 18 | 0.53% |
| `PhysicalObject/GeneratingObject/DiscontinuousTransferObject` | 18 | 0.53% |
| `PhysicalObject/TransformingObject/SignalConvertingObject` | 18 | 0.53% |
| `PhysicalObject/CoveringObject/ClosureObject` | 17 | 0.50% |
| `PhysicalObject/HoldingObject/CarryingObject` | 17 | 0.50% |
| `Activity/SupportingActivity/Operate` | 17 | 0.50% |
| `PhysicalObject/Organism/Person` | 16 | 0.47% |
| `PhysicalObject/HumanInteractionObject/MovementInteractionObject` | 16 | 0.47% |
| `PhysicalObject/ProtectingObject/FireProtectingObject` | 16 | 0.47% |
| `PhysicalObject/InterfacingObject/DetachableCoupling` | 15 | 0.44% |
| `PhysicalObject/PresentingObject/ScalarDisplay` | 15 | 0.44% |
| `PhysicalObject/SensingObject/ConcentrationSensingObject` | 15 | 0.44% |
| `PhysicalObject` | 14 | 0.41% |
| `PhysicalObject/ControllingObject/SealedFluidVaryingObject` | 14 | 0.41% |
| `PhysicalObject/GeneratingObject/MechanicalToElectricalEnergyGeneratingObject` | 13 | 0.38% |
| `PhysicalObject/ProtectingObject/PreventiveProtectingObject` | 13 | 0.38% |
| `Activity/SupportingActivity/Isolate` | 13 | 0.38% |
| `PhysicalObject/StoringObject/ElectrochemicalStoringObject` | 12 | 0.35% |
| `PhysicalObject/HoldingObject/PositioningObject` | 11 | 0.32% |
| `PhysicalObject/ProtectingObject/PressureProtectingObject` | 11 | 0.32% |
| `PhysicalObject/TransformingObject/ElectricEnergyTransformingObject` | 11 | 0.32% |
| `Activity/SupportingActivity/Admin` | 10 | 0.29% |
| `PhysicalObject/ControllingObject/SealedFluidSwitchingObject` | 10 | 0.29% |
| `Activity/MaintenanceActivity/Adjust` | 10 | 0.29% |
| `Activity/SupportingActivity/Move` | 10 | 0.29% |
| `PhysicalObject/RestrictingObject/ElectricityRestrictingObject` | 10 | 0.29% |
| `Activity/MaintenanceActivity/Calibrate` | 10 | 0.29% |
| `PhysicalObject/HumanInteractionObject/HandInteractionObject` | 9 | 0.26% |
| `PhysicalObject/GeneratingObject/ContinuousTransferObject` | 9 | 0.26% |
| `PhysicalObject/SensingObject/LevelSensingObject` | 9 | 0.26% |
| `PhysicalObject/CoveringObject/FinishingObject` | 9 | 0.26% |
| `Activity/SupportingActivity/Measure` | 9 | 0.26% |
| `PhysicalObject/PresentingObject/MultipleFormPresentingObject` | 9 | 0.26% |
| `PhysicalObject/PresentingObject/VisibleStateIndicator` | 9 | 0.26% |
| `PhysicalObject/Substance/Gas` | 8 | 0.24% |
| `PhysicalObject/StoringObject/OpenStationaryStoringObject` | 8 | 0.24% |
| `PhysicalObject/SensingObject` | 8 | 0.24% |
| `PhysicalObject/TransformingObject/ElectricEnergyConvertingObject` | 8 | 0.24% |
| `PhysicalObject/SensingObject/PressureSensingObject` | 7 | 0.21% |
| `PhysicalObject/TransformingObject/MatterReshapingObject` | 7 | 0.21% |
| `PhysicalObject/SensingObject/PowerSensingObject` | 7 | 0.21% |
| `PhysicalObject/PresentingObject/GraphicalDisplay` | 6 | 0.18% |
| `PhysicalObject/GeneratingObject/ChemicalToElectricalEnergyGeneratingObject` | 6 | 0.18% |
| `PhysicalObject/ProtectingObject/TemperatureProtectingObject` | 6 | 0.18% |
| `PhysicalObject/HoldingObject/ReinforcingObject` | 6 | 0.18% |
| `PhysicalObject/EmittingObject/AcousticWaveEmittingObject` | 6 | 0.18% |
| `PhysicalObject/InformationProcessingObject/ElectricSignalProcessingObject` | 5 | 0.15% |
| `PhysicalObject/SensingObject/AudioVisualSensingObject` | 5 | 0.15% |
| `PhysicalObject/Substance/Liquid` | 5 | 0.15% |
| `PhysicalObject/StoringObject/MechanicalEnergyStoringObject` | 5 | 0.15% |
| `PhysicalObject/DrivingObject/MechanicalEnergyDrivingObject` | 5 | 0.15% |
| `PhysicalObject/ControllingObject/OpenFlowControllingObject` | 5 | 0.15% |
| `PhysicalObject/GuidingObject/ThermalEnergyGuidingObject` | 5 | 0.15% |
| `PhysicalObject/ProtectingObject/OvercurrentProtectingObject` | 5 | 0.15% |
| `PhysicalObject/HoldingObject/FramingObject` | 5 | 0.15% |
| `PhysicalObject/ControllingObject/ElectricEarthingObject` | 5 | 0.15% |
| `PhysicalObject/InformationProcessingObject/FluidSignallingObject` | 5 | 0.15% |
| `PhysicalObject/EmittingObject/ThermalEnergyTransferObject` | 4 | 0.12% |
| `PhysicalObject/InterfacingObject/LevelConnectingObject` | 4 | 0.12% |
| `PhysicalObject/Substance/Solid` | 4 | 0.12% |
| `PhysicalObject/ControllingObject/ElectricControllingObject` | 4 | 0.12% |
| `PhysicalObject/DrivingObject/ElectromagneticLinearDrivingObject` | 4 | 0.12% |
| `PhysicalObject/SensingObject/ForceSensingObject` | 4 | 0.12% |
| `Activity/SupportingActivity/Teamwork` | 4 | 0.12% |
| `PhysicalObject/GuidingObject/OpenEnclosureGuidingObject` | 4 | 0.12% |
| `PhysicalObject/TransformingObject/OrganicPlant` | 4 | 0.12% |
| `PhysicalObject/InterfacingObject/LowVoltageConnectingObject` | 4 | 0.12% |
| `PhysicalObject/GuidingObject/ElectricSignalGuidingObject` | 4 | 0.12% |
| `PhysicalObject/SensingObject/TemperatureSensingObject` | 3 | 0.09% |
| `PhysicalObject/SensingObject/PhysicalDimensionSensingObject` | 3 | 0.09% |
| `PhysicalObject/GuidingObject/LightGuidingObject` | 3 | 0.09% |
| `PhysicalObject/ControllingObject` | 3 | 0.09% |
| `PhysicalObject/ProtectingObject/EnvironmentProtectingObject` | 3 | 0.09% |
| `PhysicalObject/SensingObject/TimeRatingObject` | 3 | 0.09% |
| `PhysicalObject/RestrictingObject/FlowRestrictor` | 3 | 0.09% |
| `PhysicalObject/InterfacingObject/CollectingInterfacingObject` | 3 | 0.09% |
| `PhysicalObject/RestrictingObject/LocalClimateStabilisingObject` | 3 | 0.09% |
| `PhysicalObject/SensingObject/FlowSensingObject` | 3 | 0.09% |
| `PhysicalObject/EmittingObject/WirelessPowerObject` | 3 | 0.09% |
| `PhysicalObject/InterfacingObject/SpaceLinkingObject` | 3 | 0.09% |
| `PhysicalObject/EmittingObject` | 2 | 0.06% |
| `PhysicalObject/GuidingObject/SolidMatterGuidingObject` | 2 | 0.06% |
| `PhysicalObject/EmittingObject/ElectricHeatingObject` | 2 | 0.06% |
| `PhysicalObject/SensingObject/TimeSensingObject` | 2 | 0.06% |
| `PhysicalObject/InterfacingObject/SealedFlowConnectingObject` | 2 | 0.06% |
| `PhysicalObject/MatterProcessingObject/ChemicalSeparatingObject` | 2 | 0.06% |
| `PhysicalObject/EmittingObject/CombustionHeatingObject` | 2 | 0.06% |
| `PhysicalObject/InterfacingObject/PotentialConnectingObject` | 2 | 0.06% |
| `PhysicalObject/MatterProcessingObject/MixingObject` | 2 | 0.06% |
| `PhysicalObject/ControllingObject/ElectricSeparatingObject` | 2 | 0.06% |
| `PhysicalObject/RestrictingObject/ReturnFlowRestrictingObject` | 2 | 0.06% |
| `Property` | 2 | 0.06% |
| `PhysicalObject/MatterProcessingObject/SurfaceTreatmentObject` | 2 | 0.06% |
| `PhysicalObject/MatterProcessingObject/AssemblingObject` | 2 | 0.06% |
| `PhysicalObject/RestrictingObject/AccessRestrictingObject` | 2 | 0.06% |
| `PhysicalObject/InterfacingObject/HighVoltageConnectingObject` | 2 | 0.06% |
| `PhysicalObject/RestrictingObject/ElectricityStabilisingObject` | 2 | 0.06% |
| `PhysicalObject/GeneratingObject/SignalGeneratingObject` | 1 | 0.03% |
| `PhysicalObject/SensingObject/ResistivitySensingObject` | 1 | 0.03% |
| `PhysicalObject/HumanInteractionObject/FingerInteractionObject` | 1 | 0.03% |
| `PhysicalObject/MatterProcessingObject` | 1 | 0.03% |
| `PhysicalObject/GuidingObject/RailObject` | 1 | 0.03% |
| `PhysicalObject/HoldingObject` | 1 | 0.03% |
| `PhysicalObject/MatterProcessingObject/ThermalSeparatingObject` | 1 | 0.03% |
| `Activity` | 1 | 0.03% |
| `PhysicalObject/GuidingObject/HighVoltageElectricEnergyGuidingObject` | 1 | 0.03% |
| `Property/DesirableProperty` | 1 | 0.03% |
| `PhysicalObject/SensingObject/FieldSensingObject` | 1 | 0.03% |
| `PhysicalObject/Substance/Mixture` | 1 | 0.03% |
| `PhysicalObject/EmittingObject/ThermalHeatingObject` | 1 | 0.03% |
| `PhysicalObject/ControllingObject/SolidSubstanceFlowVaryingObject` | 1 | 0.03% |
| `PhysicalObject/InterfacingObject/NonDetachableCoupling` | 1 | 0.03% |
| `PhysicalObject/HumanInteractionObject/FootInteractionObject` | 1 | 0.03% |
| `PhysicalObject/StoringObject/InductiveStoringObject` | 1 | 0.03% |
| `PhysicalObject/DrivingObject/MagneticForceDrivingObject` | 1 | 0.03% |
| `PhysicalObject/InformationProcessingObject/ElectricSignalRelayingObject` | 1 | 0.03% |

## 3. Relation Distribution

| Type | Count | Percentage |
|---|---:|---:|
| `hasParticipant/hasPatient` | 1206 | 51.52% |
| `hasPart` | 533 | 22.77% |
| `isA` | 364 | 15.55% |
| `hasParticipant/hasAgent` | 166 | 7.09% |
| `contains` | 38 | 1.62% |
| `hasProperty` | 34 | 1.45% |

## 4. Record Coverage

| Measurement | Records | Percentage |
|---|---:|---:|
| With entities | 1076 | 100.00% |
| Without entities | 0 | 0.00% |
| With relations | 1076 | 100.00% |
| Without relations | 0 | 0.00% |

## 5. Token Length Statistics

- Minimum: 2
- Maximum: 12
- Mean: 5.69
- Median: 6.00

## 6. Original Text Length Statistics

- Minimum: 3
- Maximum: 74
- Mean: 34.37
- Median: 34.00

## 7. Rare Entity Types

Threshold: fewer than 5 occurrences.

| Entity Type | Count |
|---|---:|
| `Activity` | 1 |
| `PhysicalObject/ControllingObject/SolidSubstanceFlowVaryingObject` | 1 |
| `PhysicalObject/DrivingObject/MagneticForceDrivingObject` | 1 |
| `PhysicalObject/EmittingObject/ThermalHeatingObject` | 1 |
| `PhysicalObject/GeneratingObject/SignalGeneratingObject` | 1 |
| `PhysicalObject/GuidingObject/HighVoltageElectricEnergyGuidingObject` | 1 |
| `PhysicalObject/GuidingObject/RailObject` | 1 |
| `PhysicalObject/HoldingObject` | 1 |
| `PhysicalObject/HumanInteractionObject/FingerInteractionObject` | 1 |
| `PhysicalObject/HumanInteractionObject/FootInteractionObject` | 1 |
| `PhysicalObject/InformationProcessingObject/ElectricSignalRelayingObject` | 1 |
| `PhysicalObject/InterfacingObject/NonDetachableCoupling` | 1 |
| `PhysicalObject/MatterProcessingObject` | 1 |
| `PhysicalObject/MatterProcessingObject/ThermalSeparatingObject` | 1 |
| `PhysicalObject/SensingObject/FieldSensingObject` | 1 |
| `PhysicalObject/SensingObject/ResistivitySensingObject` | 1 |
| `PhysicalObject/StoringObject/InductiveStoringObject` | 1 |
| `PhysicalObject/Substance/Mixture` | 1 |
| `Property/DesirableProperty` | 1 |
| `PhysicalObject/ControllingObject/ElectricSeparatingObject` | 2 |
| `PhysicalObject/EmittingObject` | 2 |
| `PhysicalObject/EmittingObject/CombustionHeatingObject` | 2 |
| `PhysicalObject/EmittingObject/ElectricHeatingObject` | 2 |
| `PhysicalObject/GuidingObject/SolidMatterGuidingObject` | 2 |
| `PhysicalObject/InterfacingObject/HighVoltageConnectingObject` | 2 |
| `PhysicalObject/InterfacingObject/PotentialConnectingObject` | 2 |
| `PhysicalObject/InterfacingObject/SealedFlowConnectingObject` | 2 |
| `PhysicalObject/MatterProcessingObject/AssemblingObject` | 2 |
| `PhysicalObject/MatterProcessingObject/ChemicalSeparatingObject` | 2 |
| `PhysicalObject/MatterProcessingObject/MixingObject` | 2 |
| `PhysicalObject/MatterProcessingObject/SurfaceTreatmentObject` | 2 |
| `PhysicalObject/RestrictingObject/AccessRestrictingObject` | 2 |
| `PhysicalObject/RestrictingObject/ElectricityStabilisingObject` | 2 |
| `PhysicalObject/RestrictingObject/ReturnFlowRestrictingObject` | 2 |
| `PhysicalObject/SensingObject/TimeSensingObject` | 2 |
| `Property` | 2 |
| `PhysicalObject/ControllingObject` | 3 |
| `PhysicalObject/EmittingObject/WirelessPowerObject` | 3 |
| `PhysicalObject/GuidingObject/LightGuidingObject` | 3 |
| `PhysicalObject/InterfacingObject/CollectingInterfacingObject` | 3 |
| `PhysicalObject/InterfacingObject/SpaceLinkingObject` | 3 |
| `PhysicalObject/ProtectingObject/EnvironmentProtectingObject` | 3 |
| `PhysicalObject/RestrictingObject/FlowRestrictor` | 3 |
| `PhysicalObject/RestrictingObject/LocalClimateStabilisingObject` | 3 |
| `PhysicalObject/SensingObject/FlowSensingObject` | 3 |
| `PhysicalObject/SensingObject/PhysicalDimensionSensingObject` | 3 |
| `PhysicalObject/SensingObject/TemperatureSensingObject` | 3 |
| `PhysicalObject/SensingObject/TimeRatingObject` | 3 |
| `Activity/SupportingActivity/Teamwork` | 4 |
| `PhysicalObject/ControllingObject/ElectricControllingObject` | 4 |
| `PhysicalObject/DrivingObject/ElectromagneticLinearDrivingObject` | 4 |
| `PhysicalObject/EmittingObject/ThermalEnergyTransferObject` | 4 |
| `PhysicalObject/GuidingObject/ElectricSignalGuidingObject` | 4 |
| `PhysicalObject/GuidingObject/OpenEnclosureGuidingObject` | 4 |
| `PhysicalObject/InterfacingObject/LevelConnectingObject` | 4 |
| `PhysicalObject/InterfacingObject/LowVoltageConnectingObject` | 4 |
| `PhysicalObject/SensingObject/ForceSensingObject` | 4 |
| `PhysicalObject/Substance/Solid` | 4 |
| `PhysicalObject/TransformingObject/OrganicPlant` | 4 |

## 8. Most Frequent Entity Surface Forms

| Entity Text (case-normalized) | Count |
|---|---:|
| change out | 141 |
| replace | 141 |
| repair | 94 |
| leaking | 71 |
| fault | 62 |
| hose | 58 |
| engine | 55 |
| unserviceable | 50 |
| air conditioner | 47 |
| oil | 46 |
| leak | 43 |
| broken | 42 |
| cylinder | 40 |
| pump | 39 |
| steering | 36 |
| blown | 35 |
| brake | 35 |
| cracked | 32 |
| tyre | 30 |
| motor | 30 |

## 9. Methodological Notes

- Entity hierarchy levels are counted separately.
- No entity categories have been merged or reinterpreted.
- Surface forms are normalized using casefold and whitespace normalization.
- Relation head and tail refer to entity indexes within the same record.
- Rare categories are flagged for review, not automatically removed.
- This dataset is an auxiliary information-extraction resource.
- Its labels are not residential maintenance classifications or severity labels.

