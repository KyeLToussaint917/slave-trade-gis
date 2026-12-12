# Convert the SlaveVoyages 2020 SPSS release into a slim, labelled CSV.
# Source: https://legacy.slavevoyages.org/voyage/downloads
#   (file: tastdb-exp-2020.sav, "Full versions of the Trans-Atlantic Slave Trade Database")
# Run from the project root:  Rscript scripts/01_convert_sav.R

suppressMessages(library(haven))

d <- read_sav("data/raw/tastdb-exp-2020.sav")
message(nrow(d), " voyages x ", ncol(d), " variables")

keep <- c(
  "VOYAGEID", "YEARAM", "NATINIMP", "TONNAGE", "TONMOD", "CREW1",
  "SLAXIMP", "SLAMIMP",                       # imputed captives embarked / disembarked
  "MJBYPTIMP", "MAJBYIMP", "MAJBYIMP1",       # principal place / region / broad region of purchase
  "MJSLPTIMP", "MJSELIMP", "MJSELIMP1",       # principal place / region / broad region of landing
  "PTDEPIMP", "DEPTREGIMP", "DEPTREGIMP1",    # place / region / broad region where voyage began
  "PORTRET", "FATE", "FATE2", "FATE3", "FATE4", "RESISTANCE",
  "VOYAGE", "MENRAT7", "WOMRAT7", "BOYRAT7", "GIRLRAT7", "CHILRAT7", "MALRAT7",
  "SHIPNAME", "CAPTAINA", "TSLMTIMP", "VYMRTIMP", "VYMRTRAT", "RIG", "EVGREEN"
)
s <- d[, intersect(keep, names(d))]

# add a *_LAB text column for every SPSS value-labelled variable
out <- s
for (n in names(s)) {
  if (is.labelled(s[[n]])) {
    out[[paste0(n, "_LAB")]] <- trimws(as.character(as_factor(s[[n]], levels = "labels")))
  }
}
out <- zap_labels(out)
write.csv(out, "data/voyages_2020_slim.csv", row.names = FALSE, na = "")
message("wrote data/voyages_2020_slim.csv")
