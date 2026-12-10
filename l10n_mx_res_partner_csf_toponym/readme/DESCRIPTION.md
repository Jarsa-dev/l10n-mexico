Glue module between *Contact CSF for Mexico* and *Toponyms for Mexico*,
installed automatically with both.

When the CSF of a contact is uploaded, its postal code selects the ZIP
location of the catalog of Correos de México, which fills the city, state,
country, colony, colony code and locality of the contact; the street2 is left
empty. The street name, exterior and interior number of the address form of
Mexico are filled too. When the postal code has several locations, the one of the colony of
the CSF is taken, else the one whose colony is in the street or the locality of
the CSF, else the first one of its municipality: the CFDI only needs the postal
code and the user can change the colony. Only when the postal code is not in
the catalog the address of the CSF is kept (colony in the street2) without ZIP
location, also when the contact had one.
