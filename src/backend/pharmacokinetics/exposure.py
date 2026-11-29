"""Public exposure API backed by the active, retained kernel revision."""
from src.backend.pharmacokinetics.exposure_v0_1 import Regimen, concentration

MODEL_ID = 'one-compartment-iv-bolus'
KERNEL_VERSION = '0.1'
__all__ = ['Regimen', 'concentration', 'MODEL_ID', 'KERNEL_VERSION']
