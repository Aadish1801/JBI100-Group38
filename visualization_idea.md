# Updated Project Directions: Enriching the Large Carnivore Attacks Dataset

## Using external data to make the project more innovative

External datasets can enrich the Large Carnivore Attacks dataset, but
the original attack dataset must remain the primary source. External
data should add context rather than replace the incident records.

This creates an opportunity to investigate not only what happens during
reported attacks, but also how the surrounding environment and human
landscape relate to the circumstances of those attacks.

Potential questions include: - Are reported attacks concentrated near
forest boundaries? - Are they associated with areas experiencing
deforestation? - Do attacks occur near villages, agricultural land or
protected areas? - Does human population density around an incident
provide useful context? - Do rainfall and temperature conditions
correspond to different encounter patterns? - Are human activities and
environmental conditions associated with different outcomes for
different carnivore species?

Five possible project directions are presented below.

------------------------------------------------------------------------

## 1. Where Humans and Carnivores Meet: The Human--Wildlife Interface

**Recommendation: strongest overall direction.**

**Main research question:** How do human activities, land use,
population distribution and habitat characteristics relate to the
circumstances of reported human--carnivore attacks?

**Target users:** Wildlife-conflict managers, conservation planners and
environmental researchers.

This direction investigates the relationship between the human landscape
and the natural environment. Instead of analysing only what people were
doing during an attack, it also investigates the surrounding
environment.

### External datasets

1.  **ESA WorldCover**
    -   Forest cover, cropland, built-up areas, grassland and shrubland.
    -   Global land-cover maps at 10-metre resolution for 2020 and 2021.
    -   https://esa-worldcover.org/
2.  **Global Forest Change**
    -   Tree-cover percentage, forest loss and year of forest loss.
    -   Global satellite observations at 30-metre resolution, with
        annual forest-loss information from 2001 onwards.
    -   https://glad.earthengine.app/view/global-forest-change
3.  **WorldPop / NASA GPWv4**
    -   Human population density and population distribution.
    -   GPWv4 provides approximately 1-km population grids for 2000,
        2005, 2010, 2015 and 2020.
    -   https://sedac.ciesin.columbia.edu/data/collection/gpw-v4
4.  **Protected Planet**
    -   Protected-area boundaries and categories.
    -   https://www.protectedplanet.net/

### Interesting questions

1.  Are reported attacks more commonly associated with forest-dominated
    or agricultural landscapes?
2.  How do reported attack circumstances differ between forest edges and
    more developed areas?
3.  How does population density around an incident relate to the
    distribution of reported attacks?
4.  Are different carnivore species associated with different landscape
    characteristics?
5.  How do fatal and non-fatal incidents differ across environmental
    settings?
6.  Are reported incidents located within, close to or far from
    protected areas?

### Innovative visualization possibilities

-   **Landscape Context Explorer:** Display attack locations on
    land-cover classifications. Users select an incident and explore the
    proportions of forest, agriculture and built-up land within a
    defined surrounding area.
-   **Human--Wildlife Proximity Explorer:** Show environmental and
    population characteristics within buffers around an incident, such
    as 1 km, 5 km and 10 km.
-   **Landscape--Outcome Matrix:** Compare species, landscape
    characteristics, human activities and fatal/non-fatal outcomes using
    a multivariate heatmap.

**Why this direction is attractive:** It connects wildlife ecology,
human geography and human behaviour, and provides a compelling reason to
use coordinated visualizations.

**Important limitation:** ESA WorldCover 2020/2021 is much newer than
most attacks in the dataset. Use it for recent incidents or as
explicitly labelled present-day landscape context, not as a
reconstruction of the landscape in 1950 or 1980.

------------------------------------------------------------------------

## 2. Exposure and Encounter Hotspots: Where Are People and Carnivores Overlapping?

**Recommendation: strongest geographical direction.**

**Main research question:** Where do reported human--carnivore attacks
occur in relation to human settlements, population distribution, roads
and wildlife habitats?

**Target users:** Regional wildlife authorities, conservation planners
and government agencies.

Instead of simply plotting attack counts on a map, this direction
introduces environmental and human-exposure information.

### External datasets

  Dataset                     What it adds
  --------------------------- ------------------------------------------
  NASA GPWv4 / WorldPop       Population distribution
  OpenStreetMap               Roads, settlements and buildings
  Global Forest Change        Forest cover and loss
  Protected Planet            Protected-area boundaries
  Administrative boundaries   More consistent geographical aggregation

OpenStreetMap data can be downloaded by country or region through
https://www.geofabrik.de/.

### Interesting questions

-   Which geographical areas have the highest numbers of reported
    attacks?
-   Are incidents clustered near roads and settlements?
-   Do different species show different geographical distributions?
-   Are attacks near agricultural areas associated with different human
    activities?
-   Do locations with high human population density show different
    incident patterns?
-   How do the characteristics of reported attacks differ between
    protected and unprotected areas?

### What makes this innovative?

The tool could combine a geographical incident map, population-density
layer, forest-cover layer, road and settlement information, and a
species/outcome comparison panel. Users could select a geographical
region and investigate its environmental characteristics and attack
profiles.

**Important limitations:** - The EDA identifies that roughly half the
incidents lack usable coordinates. Use a clearly labelled geocoded
subset and report its coverage. - Population density is not a complete
measure of human exposure. It does not tell us how many people entered
forests, worked in fields or visited wildlife habitats. - Do not call
the resulting map an attack-risk map without a suitable exposure
denominator.

------------------------------------------------------------------------

## 3. Environmental Triggers and Seasonal Patterns: Does the Environment Influence Encounter Circumstances?

**Recommendation: most interesting new analytical dimension.**

**Main research question:** How do environmental and seasonal conditions
relate to the timing, circumstances and outcomes of reported carnivore
attacks?

**Target users:** Wildlife researchers, conservation organisations and
seasonal prevention campaign planners.

The EDA already shows differences in monthly attack distributions and
seasonal patterns between species. Historical weather data could extend
this analysis.

### External datasets

1.  **ERA5 / ERA5-Land**
    -   Temperature, rainfall, humidity-related variables and other
        meteorological conditions.
    -   ERA5 is available from 1940, while ERA5-Land provides
        land-surface variables from 1950 onwards.
    -   https://cds.climate.copernicus.eu/
2.  **Satellite vegetation indices (NDVI)**
    -   Vegetation greenness, seasonal vegetation changes and
        environmental differences across regions.
    -   NDVI could help investigate seasonal changes in habitat
        conditions.

### Interesting questions

1.  Do reported attack patterns differ between wet and dry periods?
2.  Do different carnivore species show different seasonal patterns
    under different weather conditions?
3.  Are particular human activities more frequently represented during
    specific weather conditions?
4.  Do environmental conditions differ between fatal and non-fatal
    reported incidents?
5.  Does the relationship between weather and reported incidents differ
    across macro-areas?

### Innovative visualization possibilities

-   Climate × month × species heatmap.
-   Seasonal circular visualization.
-   Weather-condition versus encounter-outcome comparison.
-   Temporal explorer with selectable years and species.
-   Coordinated chart connecting environmental conditions with human
    activities.

**Why this direction is attractive:** ERA5 provides historical data that
aligns much better with the 1950--2019 attack records than modern
satellite land-cover snapshots.

**Important limitation:** Local weather extraction requires usable
coordinates. Regional or country-level weather matching is a possible
fallback, but it must be labelled at that spatial scale. Investigate
associations rather than claiming that a particular weather condition
causes an attack.

------------------------------------------------------------------------

## 4. Habitat Transformation and Human--Carnivore Conflict: Does Changing Land Use Matter?

**Main research question:** How do changes in forest cover, agricultural
expansion and human settlement relate to the geographical and temporal
distribution of reported carnivore attacks?

**Target users:** Conservation researchers, land-use planners and
environmental policymakers.

Rather than looking only at the percentage of forest in a country, this
direction investigates changes in the landscape over time.

### External datasets

  Dataset                Attributes
  ---------------------- -----------------------------------------------
  Global Forest Change   Annual forest-loss year and tree cover
  ESA WorldCover         Land-cover categories
  NASA GPWv4             Historical population density
  FAOSTAT                Agricultural land and agricultural production
  Protected Planet       Protected-area boundaries

Global Forest Change is useful because its annual forest-loss
information begins in 2001, overlapping the later years of the attack
dataset.

### Interesting questions

-   Did reported attack locations experience forest loss in the years
    preceding the incident?
-   Are attack patterns different in areas with increasing agricultural
    land?
-   How do species differ in their association with forested versus
    transformed landscapes?
-   Are attacks near recently disturbed forest areas associated with
    different human activities?
-   How do these relationships differ between geographical regions?

### Innovative visualization possibilities

1.  **Landscape Change Timeline:** An interactive timeline displaying
    forest loss and reported incidents across selected geographical
    areas.
2.  **Before-and-After Landscape Explorer:** A satellite-based
    comparison of the surrounding landscape at two different time
    points.
3.  **Land Transformation Matrix:** Compare forest cover, agriculture,
    settlements and species across regions.
4.  **Temporal-Spatial Linked Map:** Select a year and observe
    forest-loss patterns and reported incidents for that period.

**Important limitations:** Forest loss is not necessarily the same as
forest degradation. An attack occurring after forest loss does not
establish that deforestation caused the attack. Current land-cover maps
should not be used to explain historical incidents without a temporal
qualification.

------------------------------------------------------------------------

## 5. Conservation Effectiveness and Human--Wildlife Conflict: Do Protected Areas Reduce Conflict?

**Main research question:** How do the geographical distribution and
characteristics of reported human--carnivore attacks differ in relation
to protected areas and conservation landscapes?

**Target users:** Conservation organisations, protected-area managers
and policymakers.

Enrich the original attack data with protected-area boundaries and
investigate whether reported attacks occur: - Inside protected areas. -
Near protected-area boundaries. - Outside protected areas.

### External datasets

-   **Protected Planet:** Protected-area polygons and classifications.
-   **Global Forest Change:** Surrounding forest cover.
-   **WorldPop:** Nearby human population.
-   **OpenStreetMap:** Roads and settlements.

### Interesting questions

1.  What proportion of geocoded attacks occur inside and outside
    protected areas?
2.  Do different species show different spatial relationships with
    protected areas?
3.  Are reported attacks near protected-area boundaries associated with
    different human activities?
4.  Do fatal and non-fatal incidents have different geographical
    distributions?
5.  How do surrounding population density and land-cover characteristics
    differ across these locations?

### Innovative visualization possibilities

-   Protected-area boundary map with incident points.
-   Distance-to-boundary distribution visualization.
-   Species × protected-area category matrix.
-   Environmental context comparison.
-   Linked fatality and human-activity views.

**Important limitation:** This cannot establish whether protected areas
reduce attacks. Suitable comparison areas, population exposure,
reporting considerations and other confounding factors would be needed
to evaluate effectiveness. The project can investigate spatial
relationships.

------------------------------------------------------------------------

# 6. Comparison: the five directions

  -----------------------------------------------------------------------
  Direction         Main new          Innovation        Feasibility
                    dimension         potential         
  ----------------- ----------------- ----------------- -----------------
  1\.               Land cover,       Very high         High
  Human--Wildlife   population,                         
  Interface         habitat                             

  2\. Exposure &    Population,       Very high         Moderate
  Encounter         roads, geography                    
  Hotspots                                              

  3\. Environmental Historical        Very high         High
  & Seasonal        climate,                            
  Patterns          vegetation                          

  4\. Habitat       Forest loss,      Very high         Moderate
  Transformation    land-use change                     

  5\. Conservation  Protected areas,  High              Moderate
  & Protected Areas human exposure                      
  -----------------------------------------------------------------------

### Updated ranking

1.  **Human--Wildlife Interface:** Best combination of multivariate
    analysis, real-world relevance and visualization potential.
2.  **Environmental & Seasonal Patterns:** Excellent historical
    alignment and an interesting environmental dimension.
3.  **Exposure & Encounter Hotspots:** Great geographical visualization
    potential, but coordinates and exposure data are limitations.
4.  **Habitat Transformation:** Very interesting and potentially
    visually impressive, but requires more spatial processing.
5.  **Conservation & Protected Areas:** Strong policy relevance,
    although interpretation needs care.

------------------------------------------------------------------------

# 7. Final proposed project: combine the strongest parts

Rather than choosing one of the five directions in isolation, a stronger
project could combine Directions 1, 3 and 4.

## WILD ENCOUNTERS

**Exploring the relationship between human activity, carnivore attacks
and environmental change.**

An interactive visual analytics platform that investigates how human
behaviour, environmental conditions, landscape characteristics and
carnivore species relate to reported human--carnivore attacks.

### Three analytical pillars

**01. Human behaviour and encounter circumstances**

Species, activity, human characteristics, location, time and outcome.

**02. Environmental and landscape context**

Forest cover, agriculture, population density, land-use characteristics
and protected areas.

**03. Temporal and seasonal conditions**

Rainfall, temperature, month, season and forest-cover changes.

------------------------------------------------------------------------

# 8. Which external datasets should actually be downloaded?

Do not download ten different datasets immediately. That will create
unnecessary cleaning and integration work.

Start with these four:

  Priority   External dataset       Purpose
  ---------- ---------------------- ------------------------------------------
  1          ERA5 / ERA5-Land       Historical climate conditions
  2          NASA GPWv4             Historical human population distribution
  3          Global Forest Change   Forest cover and annual forest loss
  4          Protected Planet       Protected-area boundaries

Then consider ESA WorldCover for more detailed recent land-cover
classification.

### Why these four?

-   They introduce genuinely new information.
-   They are relevant to different aspects of human--carnivore
    interactions.
-   Several have historical coverage that overlaps with the attack
    records.
-   They create opportunities for spatial, temporal and multivariate
    visualization.
-   They can support linked visualizations rather than simply adding
    extra columns.

### Suggested integration strategy

The main dataset remains the individual attack incidents (5,467 incident
records in the enriched workbook).

1.  Match external information using coordinates, year and month where
    available.
2.  Add climate context such as temperature and rainfall.
3.  Add landscape context such as forest cover and forest loss.
4.  Add human-exposure context such as population density.
5.  Add conservation context such as protected-area proximity.
6.  Maintain matching-quality indicators and document the spatial and
    temporal resolution of each external attribute.

For records without coordinates, use regional-level context only where a
reliable regional match exists. Keep the spatial resolution of each
matched observation explicit.

------------------------------------------------------------------------

# 9. Visualization ideas that could make the project stand out

## A. The Encounter Fingerprint

**Most innovative concept.**

Create a visual fingerprint for different encounter profiles. Each
profile represents a combination of: - Species - Human activity -
Landscape - Season - Human characteristics - Outcome

Users could compare two profiles and identify which characteristics
distinguish them. For example, compare tiger encounters in agricultural
environments with sloth bear encounters in forest environments.

## B. The Landscape--Encounter Explorer

**Best interactive map concept.**

Users select an incident or geographical area and explore: - Surrounding
land-cover composition. - Population density. - Forest-loss history. -
Protected-area proximity. - Species and attack outcomes.

This combines geographical exploration with multivariate analysis.

## C. The Climate--Conflict Calendar

**Best temporal concept.**

An interactive seasonal calendar connecting: - Month and year. -
Rainfall and temperature. - Species. - Human activities. -
Fatal/non-fatal outcomes.

This could reveal seasonal differences that ordinary monthly bar charts
would not expose.

All three visualizations could be linked through shared filters. For
example, selecting a species in the Encounter Fingerprint updates the
geographical map and climate calendar.

------------------------------------------------------------------------

# 10. Important methodological considerations

  -----------------------------------------------------------------------
  Potential mistake                   What to do instead
  ----------------------------------- -----------------------------------
  Treating attack counts as attack    Show reported incident counts and
  risk                                clearly defined exposure measures
                                      separately

  Using 2021 land cover for a 1970    Use historical context or label it
  attack                              as modern context

  Treating missing coordinates as     Display missing spatial coverage
  zero                                

  Assuming forest loss causes attacks Investigate associations, not
                                      causation

  Comparing countries using raw       Show reporting coverage and
  attack counts                       relevant denominators

  Combining country-level and         Label their different spatial and
  incident-level data without         temporal scales
  distinction                         
  -----------------------------------------------------------------------

These considerations will strengthen the report because they demonstrate
an understanding of the limitations of the data.

------------------------------------------------------------------------

# 11. Final decision: what should the group prioritize?

The combined **Wild Encounters** direction is the strongest overall
recommendation.

A useful way to narrow the project is to decide three things:

1.  **Preferred focus**
    -   A balanced combination of human behaviour and environmental
        context.
    -   Environmental changes, forest cover and climate.
    -   Understanding fatal versus non-fatal attack circumstances.
    -   Geographical hotspots and human--wildlife overlap.
2.  **Implementation ambition**
    -   Moderate: manageable external data integration and strong linked
        views.
    -   Ambitious: several external datasets and advanced interactive
        visualizations.
3.  **Primary audience**
    -   Wildlife-conflict managers.
    -   Wildlife and environmental researchers.
    -   Conservation planners and policymakers.

### Final advice

Aim for a project that explains the relationship between human behaviour
and environmental context, rather than one that simply visualizes
attacks. That is where the enriched dataset has the greatest potential
to become an interesting and distinctive visualization project.
