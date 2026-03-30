# Visualization System Improvements

## Overview
Fixed and enhanced the visualization system to properly handle regional comparisons and provide valid, meaningful visualizations for oceanographic data comparisons between different ocean regions.

## Problems Fixed

### 1. **No Regional Identification**
**Problem**: System couldn't identify which ocean (Indian Ocean, Atlantic Ocean, etc.) data points belonged to.

**Solution**: Added `_determine_ocean_region()` method in [visualization.py](../app/services/visualization.py) that determines ocean regions based on latitude/longitude coordinates:
- Indian Ocean: 20°E to 120°E, -60°S to 30°N
- Atlantic Ocean: -80°W to 20°E
- Pacific Ocean: >120°E or <-80°W
- Southern Ocean: <-60°S
- Arctic Ocean: >66°N

### 2. **Poor Data Extraction**
**Problem**: System used regex pattern matching on text to extract metrics, leading to missing or incorrect data.

**Solution**: Enhanced data extraction in [visualize.py route](../app/routes/visualize.py) to:
- Load actual data from netCDF files when available
- Extract TEMP, PSAL, PRES variables directly from files
- Fall back to metadata or text extraction only when files aren't available

### 3. **No Regional Comparison Visualizations**
**Problem**: The "comparison" plot only compared metrics (temperature vs salinity), not regions.

**Solution**: Added new `generate_regional_comparison_plot()` method that creates:
- **Box plot comparison**: Shows distribution of metrics across different ocean regions
- **Depth profile comparison**: Shows how metrics vary with depth in different regions
- Automatic region detection from coordinates
- Color-coded regional data for easy comparison

### 4. **Query Processing Improvements**
**Problem**: System didn't detect regional comparison queries properly.

**Solution**: Enhanced [query.py route](../app/routes/query.py) to:
- Detect regional comparison keywords (compare, versus, vs, between)
- Identify ocean names in queries (Indian Ocean, Atlantic, Pacific, etc.)
- Automatically generate regional comparison visualizations for such queries
- Extract real data from netCDF files for accurate visualizations

### 5. **Prompt Builder Updates**
**Problem**: LLM prompts didn't guide the model to properly handle regional comparisons.

**Solution**: Updated [prompt_builder.py](../app/utils/prompt_builder.py) to:
- Add "regional_comparison" as a recognized intent type
- Include regional comparison guidelines in system prompt
- Extract regions_mentioned from queries
- Suggest appropriate filters for regional queries

## New Features

### Regional Comparison Plot Type
- **Endpoint**: `POST /api/v1/visualize`
- **Plot Type**: `regional_comparison`
- **Example Request**:
```json
{
  "query": "Compare temperature between Indian Ocean and Atlantic Ocean",
  "plot_type": "regional_comparison",
  "metrics": ["temperature"]
}
```

### Automatic Region Detection
Queries like these will now automatically generate regional comparison visualizations:
- "Compare temperature between Indian Ocean and Atlantic Ocean"
- "Show me salinity differences across regions"
- "What's the temperature difference between Atlantic vs Pacific?"

## Testing the Improvements

### Test Query Examples

1. **Regional Temperature Comparison**:
   ```
   Compare temperature between Indian Ocean and Atlantic Ocean
   ```

2. **Regional Salinity Comparison**:
   ```
   Show salinity differences between Atlantic and Pacific oceans
   ```

3. **Multi-region Analysis**:
   ```
   What are the temperature differences across different ocean regions?
   ```

### Expected Output

You should now see:
1. **Better Data Quality**: Real measurements from netCDF files instead of extracted text
2. **Regional Visualizations**: Side-by-side box plots and depth profiles for each region
3. **Clear Comparisons**: Color-coded regional data with legends
4. **Accurate Labels**: Proper titles, units, and region names

## Technical Details

### Files Modified

1. **[app/services/visualization.py](../app/services/visualization.py)**
   - Added `_determine_ocean_region()` method
   - Added `generate_regional_comparison_plot()` method
   - Enhanced regional context in labels

2. **[app/routes/visualize.py](../app/routes/visualize.py)**
   - Improved data extraction from netCDF files
   - Added support for `regional_comparison` plot type
   - Added netCDF4 data loading

3. **[app/routes/query.py](../app/routes/query.py)**
   - Added regional comparison detection
   - Automatic visualization type selection
   - Real data extraction from files

4. **[app/utils/prompt_builder.py](../app/utils/prompt_builder.py)**
   - Added regional comparison intent
   - Enhanced system prompt for regional queries
   - Added regions_mentioned field

### Dependencies
No new dependencies required - all changes use existing libraries:
- `netCDF4` (already in requirements.txt)
- `matplotlib`, `pandas`, `numpy` (already in use)

## Next Steps

### To Fully Test:
1. Restart the FastAPI backend:
   ```powershell
   uvicorn app.main:app --reload
   ```

2. Test with frontend by asking:
   ```
   Compare temperature between Indian Ocean and Atlantic Ocean
   ```

3. Or test directly via API:
   ```powershell
   curl -X POST "http://localhost:8000/api/v1/query" \
     -H "Content-Type: application/json" \
     -d '{"query": "Compare temperature between Indian Ocean and Atlantic"}'
   ```

### Potential Further Enhancements:
1. Add more sophisticated region boundaries (e.g., Mediterranean, Caribbean)
2. Support seasonal comparisons within regions
3. Add statistical significance testing for regional differences
4. Create interactive plotly versions for better exploration

## Troubleshooting

### If visualizations still don't work:
1. Check that netCDF files exist in `data/argo_raw/`
2. Verify coordinates are valid in the data
3. Check logs for data extraction errors
4. Ensure at least 2 regions have data for comparison

### If regions are incorrectly identified:
- The region boundaries are simplified; you may need to refine the `_determine_ocean_region()` logic for edge cases
- Check that latitude/longitude are in correct ranges (-90 to 90, -180 to 180)

## Summary

The visualization system now:
✅ Properly identifies ocean regions from coordinates
✅ Extracts real data from netCDF files
✅ Generates meaningful regional comparison visualizations
✅ Detects regional comparison queries automatically
✅ Provides clear, color-coded comparisons with proper labels

Your query "Compare temperature between Indian Ocean and Atlantic" should now generate a proper multi-panel visualization showing box plots and depth profiles for both regions!
