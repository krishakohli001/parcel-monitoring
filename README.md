# Warehouse parcel monitoring

A proof of concept that watches warehouse CCTV video and raises alerts for three problems: parcels that are thrown
or dropped, hazardous stacking, and damaged parcels before they are loaded onto a truck. Every alert goes to a person
for review. Nobody is identified and no face recognition is used.

Open source models used, downloaded automatically from Hugging Face the first time they are needed:
RT-DETRv2 (`PekingU/rtdetr_v2_r18vd`) for people and OWLv2 (`google/owlv2-base-patch16-ensemble`) for parcels. Both are
Apache 2.0. The code picks the fastest device it finds: Apple graphics (`mps`), NVIDIA (`cuda`) or the processor (`cpu`).

