Glue module between *Contact CSF for Mexico* and *Toponyms for Mexico*,
installed automatically with both.

When the CSF of a contact is uploaded, its postal code and colony select
the ZIP location of the catalog of Correos de México, which fills the city,
state, country, colony, colony code and locality of the contact. The street2
keeps only the interior number. A postal code with a single location takes it
whatever the colony; when it has several and none matches the colony of the
CSF, the address of the CSF is kept (colony in the street2) without ZIP
location, also when the contact had one, for the user to choose it.
